#!/usr/bin/env python3
"""将宽 1080px 的总结卡片 HTML 渲染为 2 倍超清长图 PNG，并自动裁掉底部多余纯色留白。

用法：
  python3 render_card.py card.html summary-card.png [--width 1080] [--height 9000]
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BROWSER_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "google-chrome",
    "chromium",
    "chromium-browser",
    "msedge",
]


def find_browser() -> str:
    env_browser = os.environ.get("CHROME_BIN")
    if env_browser and (Path(env_browser).exists() or shutil.which(env_browser)):
        return env_browser
    for item in BROWSER_CANDIDATES:
        if Path(item).exists():
            return item
        found = shutil.which(item)
        if found:
            return found
    raise SystemExit("未找到 Chrome 或 Edge 浏览器，可通过环境变量 CHROME_BIN 指定路径。")


def ensure_pillow_or_reexec() -> None:
    try:
        import PIL  # noqa: F401
        return
    except ImportError:
        pass
    for extra in ("/opt/homebrew/bin", "/usr/local/bin", str(Path.home() / ".local" / "bin")):
        if extra not in os.environ.get("PATH", ""):
            os.environ["PATH"] = extra + os.pathsep + os.environ.get("PATH", "")
    uv = shutil.which("uv")
    if uv and os.environ.get("_RENDER_CARD_REEXEC") != "1":
        env = {**os.environ, "_RENDER_CARD_REEXEC": "1"}
        res = subprocess.run([uv, "run", "--with", "pillow", "python3", __file__, *sys.argv[1:]], env=env)
        raise SystemExit(res.returncode)
    raise SystemExit("缺少 Pillow 库，请安装 uv 或执行 pip install pillow。")


def trim_bottom(image, margin: int = 110):
    rgb = image.convert("RGB")
    width, height = rgb.size
    bg = rgb.getpixel((4, height - 4))
    pixels = rgb.load()
    step = max(1, width // 270)
    for y in range(height - 1, -1, -1):
        for x in range(0, width, step):
            if sum(abs(a - b) for a, b in zip(pixels[x, y], bg)) > 24:
                return rgb.crop((0, 0, width, min(height, y + margin)))
    return rgb


def render(html_path: str, output_path: str, width: int, height: int, scale: int = 2) -> None:
    ensure_pillow_or_reexec()
    from PIL import Image

    browser = find_browser()
    html = Path(html_path).expanduser().resolve()
    out = Path(output_path).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw.png"
        subprocess.run(
            [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                f"--force-device-scale-factor={scale}",
                "--virtual-time-budget=8000",
                f"--window-size={width},{height}",
                f"--screenshot={raw}",
                html.as_uri(),
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )
        cropped = trim_bottom(Image.open(raw))
    if cropped.height >= height * scale - 110:
        raise SystemExit(f"内容高度接近上限 {height}px，请传更大的 --height（如 14000）防止底部被截断。")
    cropped.save(out)
    print(f"{out} ({cropped.width}x{cropped.height})")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("html", help="输入的 HTML 文件路径")
    parser.add_argument("output", help="输出的 PNG 图片路径")
    parser.add_argument("--width", type=int, default=1080, help="视口宽度（默认 1080）")
    parser.add_argument("--height", type=int, default=9000, help="最大渲染视口高度（默认 9000）")
    args = parser.parse_args()
    render(args.html, args.output, args.width, args.height)


if __name__ == "__main__":
    main()
