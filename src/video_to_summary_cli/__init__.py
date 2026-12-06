"""CLI installer and environment checker for the video-to-summary AI Skill."""
from __future__ import annotations

import argparse
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

SKILL_NAME = "video-to-summary"
TARGETS = {
    "claude": Path.home() / ".claude" / "skills" / SKILL_NAME,
    "cursor": Path.home() / ".cursor" / "skills" / SKILL_NAME,
    "trae": Path.home() / ".trae" / "skills" / SKILL_NAME,
    "trae-cn": Path.home() / ".trae-cn" / "skills" / SKILL_NAME,
    "codex": Path.home() / ".codex" / "skills" / SKILL_NAME,
    "agents": Path.home() / ".agents" / "skills" / SKILL_NAME,
}


def bundle_root() -> Path:
    packaged = Path(__file__).resolve().parent / "bundle"
    if (packaged / "SKILL.md").exists():
        return packaged
    repo_root = Path(__file__).resolve().parent.parent.parent
    if (repo_root / "SKILL.md").exists():
        return repo_root
    raise SystemExit("未找到内嵌的 SKILL.md 资源包。")


def check_env() -> int:
    extras = ["/opt/homebrew/bin", "/usr/local/bin", str(Path.home() / ".local" / "bin")]
    os.environ["PATH"] = os.pathsep.join([*extras, os.environ.get("PATH", "")])
    print("=== video-to-summary 环境自检 ===")
    ok = True
    print(f"  [OK] Python : {sys.version.split()[0]} ({sys.executable})")
    for tool, hint in (
        ("ffmpeg", "macOS: brew install ffmpeg | Windows: winget install Gyan.FFmpeg"),
        ("uv", "macOS: brew install uv     | Windows: winget install astral-sh.uv"),
    ):
        found = shutil.which(tool)
        if found:
            print(f"  [OK] {tool:<6} : {found}")
        else:
            ok = False
            print(f"  [缺] {tool:<6} : 未找到 -> 安装命令：{hint}")
    browsers = [
        p
        for p in (
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            shutil.which("google-chrome") or "",
            shutil.which("chromium") or "",
            shutil.which("msedge") or "",
        )
        if p and Path(p).exists()
    ]
    if browsers:
        print(f"  [OK] 浏览器 : {browsers[0]}（可用于渲染报刊风长图）")
    else:
        print("  [提示] 未检测到 Chrome/Edge，纯文字总结可用，长图渲染需安装 Chrome 或 Edge。")
    return 0 if ok else 1


def install_skill(selected: list[str], dest_override: str | None = None) -> None:
    src = bundle_root()
    destinations = [Path(dest_override).expanduser().resolve()] if dest_override else [TARGETS[k] for k in selected]
    for dst in destinations:
        if dst.is_symlink() or dst.is_file():
            dst.unlink()
        elif dst.is_dir():
            shutil.rmtree(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / "SKILL.md", dst / "SKILL.md")
        shutil.copytree(src / "scripts", dst / "scripts")
        shutil.copytree(src / "references", dst / "references")
        for py in (dst / "scripts").glob("*.py"):
            py.chmod(py.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        print(f"✓ 已安装 Skill 到：{dst}")
    print("\n安装完成！现在直接打开 Claude Code / Cursor / Codex / Antigravity，发送任意视频链接说“帮我总结这个视频”即可。")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="video-to-summary",
        description="安装或自检 video-to-summary AI 技能（支持 Claude Code / Cursor / Codex / Antigravity）",
    )
    sub = parser.add_subparsers(dest="cmd")

    p_inst = sub.add_parser("install", help="一键安装 Skill 到本地 AI 助手技能目录")
    p_inst.add_argument(
        "--target",
        choices=["all", *TARGETS.keys()],
        default="all",
        help="安装目标（默认 all，同时安装到 claude/cursor/codex/agents）",
    )
    p_inst.add_argument("--dest", help="自定义输出目录路径（可选）")

    sub.add_parser("check", help="检查本机 Python / FFmpeg / uv / 浏览器前置依赖")

    args = parser.parse_args()
    if args.cmd == "check":
        raise SystemExit(check_env())
    if args.cmd == "install":
        targets = list(TARGETS.keys()) if args.target == "all" else [args.target]
        install_skill(targets, dest_override=args.dest)
        print()
        check_env()
        return
    parser.print_help()


if __name__ == "__main__":
    main()
