import json
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import prepare_transcript as pt  # noqa: E402


class SkillIntegrityTests(unittest.TestCase):
    def test_required_files_exist(self):
        for rel in (
            "SKILL.md",
            "README.md",
            "AGENTS.md",
            "CLAUDE.md",
            "scripts/prepare_transcript.py",
            "scripts/render_card.py",
            "references/prompts-and-card.md",
            "examples/public-case-BV1BZCMzmExT/meta.json",
            "examples/public-case-BV1BZCMzmExT/transcript.tsv",
            "examples/public-case-BV1BZCMzmExT/quote-check.md",
            "examples/public-case-BV1BZCMzmExT/summary.md",
            "examples/public-case-BV1BZCMzmExT/summary-card.png",
            "site/index.html",
            "site/how-it-works.html",
        ):
            self.assertTrue((ROOT / rel).exists(), f"Missing required file: {rel}")

    def test_extract_target_and_bvid_parsing(self):
        share = "【看曼联学做人-哔哩哔哩】 https://www.bilibili.com/video/BV1BZCMzmExT/?p=2&share_source=copy_web"
        target, is_url = pt.extract_target(share)
        self.assertTrue(is_url)
        bvid, page = pt.parse_bili_url(target)
        self.assertEqual(bvid, "BV1BZCMzmExT")
        self.assertEqual(page, 2)

        bare_bv, is_url2 = pt.extract_target("帮我总结 BV1BZCMzmExT")
        self.assertTrue(is_url2)
        self.assertIn("BV1BZCMzmExT", bare_bv)

    def test_overlap_deduplication(self):
        segs = [
            {"start": 595.0, "end": 599.2, "text": "第一段末尾的话"},
            {"start": 595.4, "end": 599.5, "text": "第一段末尾的话"},
            {"start": 600.1, "end": 604.0, "text": "第二段开头的新话"},
        ]
        cleaned = pt.dedupe_overlap_segments(segs)
        self.assertEqual(len(cleaned), 2)

    def test_no_personal_paths_or_secrets_in_tracked_text(self):
        forbidden = ("/Users/", "/srv/replay", "123.56.", "DASHSCOPE_API_KEY=sk-", "FEISHU_WEBHOOK=https")
        for path in ROOT.rglob("*"):
            if not path.is_file() or ".git" in path.parts or path.suffix in (".png", ".jpg", ".zip", ".pyc"):
                continue
            content = path.read_text(encoding="utf-8", errors="ignore")
            for token in forbidden:
                if path.name == "test_skill_integrity.py":
                    continue
                self.assertNotIn(token, content, f"Forbidden token {token!r} leaked in {path.relative_to(ROOT)}")

    def test_example_meta_and_transcript_match(self):
        meta = json.loads((ROOT / "examples/public-case-BV1BZCMzmExT/meta.json").read_text(encoding="utf-8"))
        lines = (ROOT / "examples/public-case-BV1BZCMzmExT/transcript.tsv").read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(meta["segment_count"], len(lines))
        self.assertFalse(meta["audio_file"].startswith("/"))

    def test_cli_help_runs(self):
        for script in ("scripts/prepare_transcript.py", "scripts/render_card.py"):
            res = subprocess.run([sys.executable, str(ROOT / script), "--help"], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr)

    def test_skill_zip_has_root_skill_md(self):
        zip_path = ROOT / "site/assets/video-to-summary-skill.zip"
        self.assertTrue(zip_path.exists())
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = zf.namelist()
            self.assertIn("SKILL.md", names, f"SKILL.md must be at zip root for WorkBuddy/Trae import, got: {names}")
            self.assertIn("scripts/prepare_transcript.py", names)
            self.assertIn("scripts/render_card.py", names)
            self.assertGreater(len(zf.read("SKILL.md")), 500)


if __name__ == "__main__":
    unittest.main()
