#!/usr/bin/env python3
"""将视频/播客链接或本地音视频一键转为带精确时间戳的文字稿（transcript.tsv + meta.json）。

支持输入：
  1. B 站视频链接、b23.tv 短链、手机端复制的带标题分享文本（支持 ?p= 分 P）
     - 内置纯标准库分片 Range 下载器，自动规避 yt-dlp 在 B 站 CDN 上的 HTTP 567 / 412 报错，免登录直取纯音频
     - 若传入 --cookies 且稿件已有字幕，优先秒级拉取自带字幕
  2. 小宇宙播客单集链接（xiaoyuzhoufm.com/episode/...），免装插件直提原音频
  3. YouTube 等其他在线音视频链接（自动调用 yt-dlp 或 uvx yt-dlp）
  4. 本地任意视频/音频文件（.mp4/.mov/.mkv/.flv/.mp3/.m4a/.wav/.ogg 等）

支持转写后端（--backend）：
  - auto（默认）：Apple Silicon Mac 自动走本地 mlx-whisper（whisper-large-v3-turbo）；
                  Windows / Linux / Intel Mac 自动走本地 faster-whisper
  - mlx         ：强制使用 Apple Silicon MLX Whisper（支持离线缓存极速启动）
  - faster      ：强制使用跨平台 faster-whisper（CPU / CUDA）
  - dashscope   ：使用阿里云百炼 paraformer-v2 云端极速转写（需环境变量 DASHSCOPE_API_KEY）
"""
from __future__ import annotations

import argparse
import http.cookiejar
import json
import math
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import wave
from pathlib import Path

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
BVID_RE = re.compile(r"(BV[0-9A-Za-z]{10})")
URL_RE = re.compile(r"https?://[^\s\"'<>】）\]]+")


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", file=sys.stderr, flush=True)


def ensure_path_env() -> None:
    extras = ["/opt/homebrew/bin", "/usr/local/bin", str(Path.home() / ".local" / "bin")]
    cur = os.environ.get("PATH", "")
    parts = cur.split(os.pathsep) if cur else []
    for p in extras:
        if p not in parts and Path(p).is_dir():
            parts.insert(0, p)
    os.environ["PATH"] = os.pathsep.join(parts)


def fmt_hms(seconds: float) -> str:
    sec = max(0, int(seconds))
    return f"{sec // 3600:02d}:{(sec // 60) % 60:02d}:{sec % 60:02d}"


def extract_target(raw: str) -> tuple[str, bool]:
    """返回 (路径或URL, 是否为URL)。支持从手机分享文案中直接提取 URL 或 BV 号。"""
    text = raw.strip()
    local = Path(text).expanduser()
    if local.exists():
        return str(local.resolve()), False
    m_url = URL_RE.search(text)
    if m_url:
        return m_url.group(0), True
    m_bv = BVID_RE.search(text)
    if m_bv:
        return f"https://www.bilibili.com/video/{m_bv.group(1)}/", True
    raise SystemExit(f"无法识别输入（既不是存在的本地文件，也不是有效链接或 BV 号）：{raw}")


def resolve_redirect(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.geturl()


def parse_bili_url(url: str) -> tuple[str | None, int]:
    if "b23.tv/" in url:
        url = resolve_redirect(url)
    m = BVID_RE.search(url)
    if not m:
        return None, 1
    parsed = urllib.parse.urlparse(url)
    qs = urllib.parse.parse_qs(parsed.query)
    try:
        page = max(1, int(qs.get("p", ["1"])[0]))
    except ValueError:
        page = 1
    return m.group(1), page


def download_ranged(url: str, dest: Path, headers: dict[str, str], chunk_size: int = 1024 * 1024) -> None:
    """使用 1MB Range 分片请求下载 B 站 DASH 媒体流，避免整段直连触发 CDN 403 / 567。"""
    pos = 0
    total: int | None = None
    with open(dest, "wb") as out:
        while total is None or pos < total:
            end = pos + chunk_size - 1 if total is None else min(pos + chunk_size - 1, total - 1)
            last_err: Exception | None = None
            for attempt in range(4):
                try:
                    req = urllib.request.Request(url, headers={**headers, "Range": f"bytes={pos}-{end}"})
                    with urllib.request.urlopen(req, timeout=30) as resp:
                        if total is None:
                            cr = resp.headers.get("Content-Range", "")
                            m = re.search(r"/(\d+)", cr)
                            if m:
                                total = int(m.group(1))
                        data = resp.read()
                    last_err = None
                    break
                except Exception as exc:
                    last_err = exc
                    time.sleep(0.8 * (attempt + 1))
            if last_err is not None:
                raise RuntimeError(f"分片下载失败 (offset={pos}): {last_err}")
            if not data:
                break
            out.write(data)
            pos += len(data)
            if total is None:
                break


def fetch_bilibili(bvid: str, page: int, out_dir: Path, cookie_file: str | None = None) -> dict:
    cj = http.cookiejar.MozillaCookieJar() if cookie_file else http.cookiejar.CookieJar()
    if cookie_file and Path(cookie_file).exists():
        try:
            cj.load(cookie_file, ignore_discard=True, ignore_expires=True)  # type: ignore[attr-defined]
        except Exception as exc:
            log(f"读取 Cookie 文件失败，退回免登录模式：{exc}")
            cj = http.cookiejar.CookieJar()

    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    referer = f"https://www.bilibili.com/video/{bvid}/"
    headers = {"User-Agent": UA, "Referer": referer, "Origin": "https://www.bilibili.com"}

    log(f"正在访问 B 站页面获取会话与稿件信息：{bvid} (P{page})")
    opener.open(urllib.request.Request(referer, headers=headers), timeout=20).read()

    view_raw = json.loads(
        opener.open(
            urllib.request.Request(f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}", headers=headers),
            timeout=20,
        ).read()
    )
    if view_raw.get("code") != 0:
        raise RuntimeError(f"获取 B 站稿件信息失败：{view_raw}")
    vdata = view_raw["data"]
    pages = vdata.get("pages") or []
    if page > len(pages) and pages:
        raise RuntimeError(f"稿件只有 {len(pages)} 个分 P，无法读取 P{page}")
    cid = pages[page - 1]["cid"] if pages else vdata["cid"]
    part_title = pages[page - 1].get("part", "") if len(pages) > 1 else ""
    title = vdata.get("title", bvid)
    if part_title and part_title != title:
        title = f"{title} (P{page}: {part_title})"
    author = (vdata.get("owner") or {}).get("name", "")
    duration = float(pages[page - 1].get("duration") if pages else vdata.get("duration") or 0)
    canonical_url = f"https://www.bilibili.com/video/{bvid}/" + (f"?p={page}" if page > 1 else "")

    # 1. 检查是否有可直接读取的公开/已登录 CC 字幕
    try:
        pinfo = json.loads(
            opener.open(
                urllib.request.Request(
                    f"https://api.bilibili.com/x/player/v2?bvid={bvid}&cid={cid}", headers=headers
                ),
                timeout=15,
            ).read()
        ).get("data") or {}
        subs = (pinfo.get("subtitle") or {}).get("subtitles") or []
        for sub in subs:
            sub_url = sub.get("subtitle_url") or ""
            if sub_url:
                if sub_url.startswith("//"):
                    sub_url = "https:" + sub_url
                sub_json = json.loads(urllib.request.urlopen(urllib.request.Request(sub_url, headers=headers), timeout=20).read())
                body = sub_json.get("body") or []
                if body:
                    segments = [
                        {"start": float(item["from"]), "end": float(item["to"]), "text": str(item.get("content", "")).strip()}
                        for item in body
                        if str(item.get("content", "")).strip()
                    ]
                    log(f"命中 B 站现成字幕（{sub.get('lan_doc', sub.get('lan', 'unknown'))}），共 {len(segments)} 条，免去语音转写！")
                    return {
                        "title": title,
                        "author": author,
                        "bvid": bvid,
                        "page": page,
                        "duration": duration,
                        "source_url": canonical_url,
                        "segments": segments,
                        "method": f"bilibili-subtitle:{sub.get('lan', 'cc')}",
                    }
    except Exception as exc:
        log(f"字幕探测跳过，准备下载纯音频：{exc}")

    # 2. 免登录分片拉取轻量音频流
    play_raw = json.loads(
        opener.open(
            urllib.request.Request(
                f"https://api.bilibili.com/x/player/playurl?bvid={bvid}&cid={cid}&fnval=16", headers=headers
            ),
            timeout=20,
        ).read()
    )
    if play_raw.get("code") != 0:
        raise RuntimeError(f"获取 B 站音频流失败：{play_raw}")
    dash = (play_raw.get("data") or {}).get("dash") or {}
    audios = sorted(dash.get("audio") or [], key=lambda x: x.get("bandwidth", 999999))
    if not audios:
        raise RuntimeError("未找到可用的 DASH 音频轨道（该视频可能是付费番剧或受地区限制）")

    # 优先选 64k~128k 轻量音轨，人声清晰且体积最小（1小时约 25~45MB）
    chosen = audios[0]
    urls = [chosen["baseUrl"]] + (chosen.get("backupUrl") or [])
    m4a_path = out_dir / "audio.m4a"
    last_error: Exception | None = None
    for candidate in urls:
        host = urllib.parse.urlparse(candidate).netloc
        try:
            log(f"正在下载纯音频流（节点 {host}）...")
            t0 = time.time()
            download_ranged(candidate, m4a_path, headers)
            mb = m4a_path.stat().st_size / 1024 / 1024
            log(f"纯音频下载完成：{mb:.2f} MB（耗时 {time.time() - t0:.1f}s）")
            last_error = None
            break
        except Exception as exc:
            log(f"节点 {host} 下载失败，尝试备用节点：{exc}")
            last_error = exc
            m4a_path.unlink(missing_ok=True)
    if last_error is not None or not m4a_path.exists():
        raise RuntimeError(f"所有 B 站音频 CDN 节点均下载失败：{last_error}")

    return {
        "title": title,
        "author": author,
        "bvid": bvid,
        "page": page,
        "duration": duration,
        "source_url": canonical_url,
        "audio_file": str(m4a_path),
    }


def fetch_xiaoyuzhou(url: str, out_dir: Path) -> dict:
    log(f"正在解析小宇宙播客单集页面：{url}")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
    m_audio = re.search(r'<meta[^>]+property=["\']og:audio["\'][^>]+content=["\']([^"\']+)["\']', html)
    if not m_audio:
        raise RuntimeError("未在小宇宙页面找到 og:audio 音频直链")
    audio_url = m_audio.group(1)
    m_title = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html)
    title = m_title.group(1).strip() if m_title else "小宇宙播客单集"
    ext = Path(urllib.parse.urlparse(audio_url).path).suffix or ".m4a"
    dest = out_dir / f"audio{ext}"
    log(f"正在下载播客音频：{title}")
    with urllib.request.urlopen(urllib.request.Request(audio_url, headers={"User-Agent": UA}), timeout=120) as resp, open(dest, "wb") as out:
        shutil.copyfileobj(resp, out)
    return {"title": title, "author": "", "duration": 0.0, "source_url": url, "audio_file": str(dest)}


def ytdlp_cmd() -> list[str]:
    if shutil.which("yt-dlp"):
        return ["yt-dlp"]
    if shutil.which("uvx"):
        return ["uvx", "yt-dlp"]
    raise RuntimeError("未找到 yt-dlp 或 uvx，请先安装 uv（https://docs.astral.sh/uv/）或 brew install yt-dlp")


def fetch_generic_url(url: str, out_dir: Path, cookie_file: str | None = None) -> dict:
    cmd = ytdlp_cmd()
    extra = ["--cookies", cookie_file] if cookie_file else []
    log(f"正在使用 {' '.join(cmd)} 解析在线媒体信息...")
    info_proc = subprocess.run(
        [*cmd, "--dump-json", "--no-playlist", *extra, url],
        capture_output=True,
        text=True,
        check=True,
    )
    info = json.loads(info_proc.stdout.splitlines()[0])
    title = info.get("title") or "在线视频"
    author = info.get("uploader") or info.get("channel") or ""
    duration = float(info.get("duration") or 0)
    out_tmpl = str(out_dir / "audio.%(ext)s")
    subprocess.run(
        [*cmd, "--no-playlist", "-f", "ba[acodec!=none]/bestaudio/best", "-o", out_tmpl, *extra, url],
        check=True,
    )
    candidates = [p for p in out_dir.glob("audio.*") if p.suffix not in (".part", ".ytdl")]
    if not candidates:
        raise RuntimeError("音频下载失败，未找到输出文件")
    return {
        "title": title,
        "author": author,
        "duration": duration,
        "source_url": url,
        "audio_file": str(candidates[0]),
    }


def extract_wav_16k(media_path: Path, wav_path: Path) -> float:
    if not shutil.which("ffmpeg"):
        raise RuntimeError("未找到 ffmpeg，请先安装（Mac: brew install ffmpeg / Win: winget install Gyan.FFmpeg）")
    log("正在提取 16kHz 单声道人声 WAV...")
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-y",
            "-v",
            "error",
            "-i",
            str(media_path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            str(wav_path),
        ],
        check=True,
    )
    with wave.open(str(wav_path), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def make_windows(duration: float, chunk: float = 600.0, overlap: float = 8.0) -> list[tuple[float, float]]:
    if duration <= chunk:
        return [(0.0, duration)]
    windows: list[tuple[float, float]] = []
    start = 0.0
    while start < duration:
        end = min(duration, start + chunk)
        windows.append((start, end))
        if end >= duration:
            break
        start = end - overlap
    return windows


def dedupe_overlap_segments(segments: list[dict]) -> list[dict]:
    """合并分块转写重叠边界处的重复句子。"""
    cleaned: list[dict] = []
    for seg in segments:
        text = (seg.get("text") or "").strip()
        if not text:
            continue
        if cleaned:
            prev = cleaned[-1]
            if abs(seg["start"] - prev["start"]) < 2.5 and seg["text"] == prev["text"]:
                continue
            if seg["start"] < prev["end"] - 0.5 and seg["text"] == prev["text"]:
                continue
        cleaned.append({"start": float(seg["start"]), "end": float(seg["end"]), "text": text})
    return cleaned


def run_mlx_whisper(wav_path: Path, out_dir: Path, model_repo: str, language: str) -> list[dict]:
    """调用 Apple Silicon MLX Whisper 按 10 分钟窗口转写，支持断点续跑。"""
    helper = out_dir / "_mlx_worker.py"
    windows_dir = out_dir / "windows"
    windows_dir.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav_path), "rb") as wf:
        duration = wf.getnframes() / float(wf.getframerate())
    windows = make_windows(duration, chunk=600.0, overlap=8.0)

    helper.write_text(
        """import json, sys, wave, numpy as np, mlx_whisper
from pathlib import Path

wav_path, windows_json, out_dir, repo, lang = sys.argv[1:6]
windows = json.loads(windows_json)
out = Path(out_dir)
all_segs = []
for idx, (w_start, w_end) in enumerate(windows):
    cache = out / f"win-{idx:04d}.json"
    if cache.exists():
        segs = json.loads(cache.read_text(encoding="utf-8"))
    else:
        print(f"[ASR] 转写分片 {idx + 1}/{len(windows)} ({w_start:.0f}s ~ {w_end:.0f}s)...", file=sys.stderr, flush=True)
        with wave.open(wav_path, "rb") as wf:
            wf.setpos(int(w_start * 16000))
            samples = np.frombuffer(wf.readframes(int((w_end - w_start) * 16000)), dtype="<i2").astype(np.float32) / 32768.0
        res = mlx_whisper.transcribe(
            samples,
            path_or_hf_repo=repo,
            language=None if lang == "auto" else lang,
            temperature=0.0,
            condition_on_previous_text=False,
            initial_prompt="以下是简体中文普通话的语音转写，包含准确标点符号。" if lang == "zh" else None,
        )
        segs = []
        for s in res.get("segments") or []:
            a = max(w_start, w_start + float(s["start"]))
            b = min(w_end, w_start + float(s["end"]))
            txt = (s.get("text") or "").strip()
            if b > a and txt:
                segs.append({"start": round(a, 2), "end": round(b, 2), "text": txt})
        cache.write_text(json.dumps(segs, ensure_ascii=False, indent=2), encoding="utf-8")
    all_segs.extend(segs)
(out / "raw_segments.json").write_text(json.dumps(all_segs, ensure_ascii=False), encoding="utf-8")
""",
        encoding="utf-8",
    )

    args_tail = [str(wav_path), json.dumps(windows), str(windows_dir), model_repo, language]
    # 优先检测当前 Python 是否直装了 mlx_whisper；否则通过 uv 自动拉起隔离环境（先试离线缓存再联网）
    has_direct = subprocess.run([sys.executable, "-c", "import mlx_whisper"], capture_output=True).returncode == 0
    if has_direct:
        subprocess.run([sys.executable, str(helper), *args_tail], check=True)
    elif shutil.which("uv"):
        hf_cache = Path.home() / ".cache" / "huggingface" / "hub" / f"models--{model_repo.replace('/', '--')}"
        if hf_cache.exists():
            env_off = {**os.environ, "HF_HUB_OFFLINE": "1"}
            r = subprocess.run(
                ["uv", "run", "--offline", "--python", "3.12", "--with", "mlx-whisper", "python3", str(helper), *args_tail],
                env=env_off,
            )
            if r.returncode != 0:
                subprocess.run(
                    ["uv", "run", "--python", "3.12", "--with", "mlx-whisper", "python3", str(helper), *args_tail],
                    check=True,
                )
        else:
            log("首次运行正在自动准备本地 MLX Whisper 语音模型（后续将秒级离线复用）...")
            subprocess.run(
                ["uv", "run", "--python", "3.12", "--with", "mlx-whisper", "python3", str(helper), *args_tail],
                check=True,
            )
    else:
        raise RuntimeError("未找到 mlx_whisper 或 uv，请先安装 uv（brew install uv）")

    helper.unlink(missing_ok=True)
    raw = json.loads((windows_dir / "raw_segments.json").read_text(encoding="utf-8"))
    return dedupe_overlap_segments(raw)


def run_faster_whisper(wav_path: Path, out_dir: Path, language: str) -> list[dict]:
    """跨平台本地转写回退方案（支持 Windows / Linux / Intel Mac）。"""
    helper = out_dir / "_fw_worker.py"
    out_json = out_dir / "fw_segments.json"
    helper.write_text(
        """import json, sys
from faster_whisper import WhisperModel

wav_path, out_json, lang = sys.argv[1:4]
model = WhisperModel("small", device="auto", compute_type="int8")
segments, _ = model.transcribe(
    wav_path,
    language=None if lang == "auto" else lang,
    beam_size=5,
    vad_filter=True,
    condition_on_previous_text=False,
    initial_prompt="以下是简体中文普通话的语音转写，包含准确标点符号。" if lang == "zh" else None,
)
rows = [{"start": round(float(s.start), 2), "end": round(float(s.end), 2), "text": s.text.strip()} for s in segments if s.text.strip()]
with open(out_json, "w", encoding="utf-8") as f:
    json.dump(rows, f, ensure_ascii=False)
""",
        encoding="utf-8",
    )
    if subprocess.run([sys.executable, "-c", "import faster_whisper"], capture_output=True).returncode == 0:
        subprocess.run([sys.executable, str(helper), str(wav_path), str(out_json), language], check=True)
    elif shutil.which("uv"):
        subprocess.run(
            ["uv", "run", "--python", "3.11", "--with", "faster-whisper", "python3", str(helper), str(wav_path), str(out_json), language],
            check=True,
        )
    else:
        raise RuntimeError("未找到 faster-whisper 或 uv，请先安装 uv（https://docs.astral.sh/uv/）")
    helper.unlink(missing_ok=True)
    return json.loads(out_json.read_text(encoding="utf-8"))


def run_dashscope_paraformer(wav_path: Path, out_dir: Path) -> list[dict]:
    """可选云端极速转写：阿里云百炼 paraformer-v2（需设置环境变量 DASHSCOPE_API_KEY）。"""
    api_key = os.environ.get("DASHSCOPE_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("使用 --backend dashscope 需要设置环境变量 DASHSCOPE_API_KEY")
    ogg_path = out_dir / "upload.ogg"
    subprocess.run(
        ["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(wav_path), "-c:a", "libopus", "-b:a", "32k", str(ogg_path)],
        check=True,
    )
    base = "https://dashscope.aliyuncs.com"
    auth = {"Authorization": f"Bearer {api_key}"}
    policy = json.loads(
        urllib.request.urlopen(
            urllib.request.Request(f"{base}/api/v1/uploads?action=getPolicy&model=paraformer-v2", headers=auth),
            timeout=30,
        ).read()
    )["data"]
    key = f"{policy['upload_dir']}/{ogg_path.name}"
    boundary = uuid.uuid4().hex
    fields = {
        "OSSAccessKeyId": policy["oss_access_key_id"],
        "Signature": policy["signature"],
        "policy": policy["policy"],
        "x-oss-object-acl": policy["x_oss_object_acl"],
        "x-oss-forbid-overwrite": policy["x_oss_forbid_overwrite"],
        "key": key,
        "success_action_status": "200",
    }
    chunks = [f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items()]
    chunks.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{ogg_path.name}"\r\nContent-Type: audio/ogg\r\n\r\n'.encode()
    )
    body = b"".join(chunks) + ogg_path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    up_req = urllib.request.Request(
        policy["upload_host"],
        data=body,
        headers={**auth, "Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    urllib.request.urlopen(up_req, timeout=300).read()
    ogg_path.unlink(missing_ok=True)

    sub_req = urllib.request.Request(
        f"{base}/api/v1/services/audio/asr/transcription",
        data=json.dumps({"model": "paraformer-v2", "input": {"file_urls": [f"oss://{key}"]}}).encode(),
        headers={
            **auth,
            "Content-Type": "application/json",
            "X-DashScope-Async": "enable",
            "X-DashScope-OssResourceResolve": "enable",
        },
        method="POST",
    )
    task_id = json.loads(urllib.request.urlopen(sub_req, timeout=60).read())["output"]["task_id"]
    log(f"已提交百炼 paraformer-v2 云端转写任务：{task_id}")
    while True:
        time.sleep(4)
        st = json.loads(
            urllib.request.urlopen(urllib.request.Request(f"{base}/api/v1/tasks/{task_id}", headers=auth), timeout=30).read()
        )["output"]
        if st.get("task_status") == "SUCCEEDED":
            res_url = st["results"][0]["transcription_url"]
            data = json.loads(urllib.request.urlopen(res_url, timeout=60).read())
            rows = []
            for tr in data.get("transcripts") or []:
                for s in tr.get("sentences") or []:
                    txt = (s.get("text") or "").strip()
                    if txt:
                        rows.append({"start": round(s["begin_time"] / 1000.0, 2), "end": round(s["end_time"] / 1000.0, 2), "text": txt})
            return rows
        if st.get("task_status") in ("FAILED", "CANCELED", "UNKNOWN"):
            raise RuntimeError(f"百炼转写失败：{st}")


def write_outputs(out_dir: Path, meta: dict, segments: list[dict]) -> None:
    tsv_path = out_dir / "transcript.tsv"
    lines = [f"{s['start']:.2f}\t{s['end']:.2f}\t{fmt_hms(s['start'])}\t{s['text']}" for s in segments]
    tsv_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    meta["segment_count"] = len(segments)
    meta["duration_hms"] = fmt_hms(meta.get("duration") or (segments[-1]["end"] if segments else 0))
    meta["transcript_tsv"] = str(tsv_path)
    (out_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    ensure_path_env()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", help="B 站链接 / 分享口令 / 播客链接 / 其他视频链接 / 本地音视频路径")
    parser.add_argument("-o", "--out-dir", required=True, help="输出工作目录（写入 meta.json 与 transcript.tsv）")
    parser.add_argument("--backend", choices=["auto", "mlx", "faster", "dashscope"], default="auto", help="语音转写引擎")
    parser.add_argument("--language", default="zh", help="语言代码（默认 zh，多语种可设 auto）")
    parser.add_argument("--mlx-model", default="mlx-community/whisper-large-v3-turbo", help="MLX Whisper 模型名或本地目录")
    parser.add_argument("--cookies", help="可选：Netscape 格式 cookies.txt（用于读取需登录字幕或大会员音轨）")
    args = parser.parse_args()

    out_dir = Path(args.out_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    # 幂等支持：若已有转写结果直接复用
    if (out_dir / "transcript.tsv").exists() and (out_dir / "meta.json").exists():
        log(f"检测到已有转写产物，直接复用：{out_dir / 'transcript.tsv'}")
        print(json.dumps(json.loads((out_dir / "meta.json").read_text(encoding="utf-8")), ensure_ascii=False, indent=2))
        return

    target, is_url = extract_target(args.source)
    if not is_url:
        local_path = Path(target)
        meta = {
            "title": local_path.stem,
            "author": "",
            "source_path": str(local_path),
            "duration": 0.0,
        }
        audio_source = local_path
    else:
        bvid, page = parse_bili_url(target)
        if bvid:
            info = fetch_bilibili(bvid, page, out_dir, cookie_file=args.cookies)
            if "segments" in info:
                segs = info.pop("segments")
                write_outputs(out_dir, info, segs)
                print(json.dumps(info, ensure_ascii=False, indent=2))
                return
            meta = info
            audio_source = Path(info["audio_file"])
        elif "xiaoyuzhoufm.com/episode/" in target:
            info = fetch_xiaoyuzhou(target, out_dir)
            meta = info
            audio_source = Path(info["audio_file"])
        else:
            info = fetch_generic_url(target, out_dir, cookie_file=args.cookies)
            meta = info
            audio_source = Path(info["audio_file"])

    wav_path = out_dir / "audio_16k.wav"
    actual_duration = extract_wav_16k(audio_source, wav_path)
    meta["duration"] = round(actual_duration, 2)

    backend = args.backend
    if backend == "auto":
        backend = "mlx" if (sys.platform == "darwin" and platform.machine() == "arm64") else "faster"

    t0 = time.time()
    if backend == "mlx":
        segments = run_mlx_whisper(wav_path, out_dir, args.mlx_model, args.language)
    elif backend == "faster":
        segments = run_faster_whisper(wav_path, out_dir, args.language)
    elif backend == "dashscope":
        segments = run_dashscope_paraformer(wav_path, out_dir)
    else:
        raise RuntimeError(f"未知后端：{backend}")

    wav_path.unlink(missing_ok=True)
    meta["method"] = f"asr:{backend}"
    meta["transcribe_seconds"] = round(time.time() - t0, 2)
    write_outputs(out_dir, meta, segments)
    log(f"全部完成！共 {len(segments)} 条带时间戳字幕 → {out_dir / 'transcript.tsv'}")
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
