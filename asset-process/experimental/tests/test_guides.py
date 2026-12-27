"""Keep the handoff, instructions and CLI in agreement."""
from contextlib import chdir
from pathlib import Path
import json
import os
import re
import shlex
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "kit")]
import run
from osrskit import config
from study import brief, files, reviewer


class Instructions(unittest.TestCase):
    def test_local_documentation_links_and_sections(self):
        for doc in HERE.glob("*.md"):
            text = doc.read_text(encoding="utf8")
            for link in re.findall(r"\]\(([^)]+)\)", text):
                with self.subTest(doc=doc.name, link=link):
                    name, _, fragment = link.partition("#")
                    target = (doc.parent / name).resolve() if name else doc
                    self.assertTrue(target.is_relative_to(HERE.parent))
                    self.assertTrue(target.is_file(), link)
                    if fragment:
                        headings = re.findall(r"^#+ (.+)$", target.read_text(encoding="utf8"), re.M)
                        ids = [re.sub(r"[^\w -]", "", x.strip().lower()).replace(" ", "-")
                               for x in headings]
                        self.assertIn(fragment, ids)
            for example in re.findall(r"^```json\n(.*?)^```", text, re.M | re.S):
                json.loads(example)

    def test_commands_reach_the_documented_experimental_parser(self):
        parser = run.parser()
        commands = set()
        for doc in HERE.glob("*.md"):
            for line in re.findall(r"& \$P \$X ([^`\n]+)", doc.read_text(encoding="utf8")):
                if "--help" in line:
                    continue
                with self.subTest(doc=doc.name, line=line):
                    args = parser.parse_args(shlex.split(line))
                    commands.add(args.command)
                    if args.command == "native":
                        allowed = run.REVIEW[args.tool]
                        if allowed:
                            self.assertIn(args.args[0], allowed)
        self.assertEqual(commands, {"doctor", "test", "demo", "sheet", "native"})

    def test_maker_commands_leave_both_reference_files_intact(self):
        for make in (brief.template, brief.sheet_only_template):
            text = make(317, 3)
            self.assertIn("--high 317", text)
            self.assertIn("size 3", text)
            self.assertIn("clips {}", text)
            commands = re.findall(r"^    & \$P \$K (.+)", text, re.M)
            self.assertGreaterEqual(len(commands), 7)
            for command in commands:
                words = command.split()
                if words[0] == "sheet":
                    out = words[4] if words[1] == "beside" else words[3]
                    self.assertNotIn(out, {"sheet.png", "above.png"})

    def test_reserve_rechecked_during_a_long_command(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source = root / "main_file_cache.dat2"
            source.write_bytes(b"cache")
            output = root / "overlay" / source.name
            args = (source, output)
            with patch("study.reviewer.shutil.disk_usage") as disk:
                disk.return_value.free = reviewer.HEADROOM + source.stat().st_size
                reviewer.before_copy(root, "shutil.copyfile", args)
                disk.return_value.free -= 1
                with self.assertRaisesRegex(ValueError, "free"):
                    reviewer.before_copy(root, "shutil.copyfile", args)
                reviewer.before_copy(root / "elsewhere", "shutil.copyfile", args)
                reviewer.before_copy(root, "shutil.copyfile", (root / "notes.txt", output))
                reviewer.before_copy(root, "open", ())
                self.assertEqual(disk.call_count, 2)
            self.assertFalse(output.exists())

    def test_reviewer_preserves_arguments_and_reclaims_failed_runs(self):
        with tempfile.TemporaryDirectory() as temp:
            cache, scratch = Path(temp) / "cache", Path(temp) / "scratch"
            cache.mkdir()
            (cache / "main_file_cache.dat2").write_bytes(b"sample")
            previous = dict(OSRSKIT_CACHE239=str(cache), OSRSKIT_SCRATCH=str(scratch), OSRSKIT_LIMIT="4")
            calls = []
            def invoke(argv):
                folder = config.path("scratch")
                self.assertEqual(folder.parent, scratch.resolve())
                self.assertEqual(os.environ.get("OSRSKIT_LIMIT"), "1")
                (folder/"generated").write_text("temporary")
                calls.append(argv[2:])
                return type("Result", (), {"returncode": 3})()

            with chdir(temp), patch.dict(os.environ, previous), patch("study.reviewer.shutil.disk_usage") as disk:
                disk.return_value.free = 45 << 30
                config.path.cache_clear()
                self.addCleanup(config.path.cache_clear)
                cmd = ["gear", "motion", str(Path(temp) / "an outfit"), "819,824", "--sex", "f"]
                with patch("run.subprocess.run", side_effect=invoke):
                    with self.assertRaises(ValueError):
                        run.main(["native", "gear", "build", cmd[2]])
                    with self.assertRaises(ValueError):
                        run.main(["native", "board", str(HERE.parent / "kit")])
                    self.assertEqual(run.main(["native", *cmd]), 3)
                self.assertEqual(calls, [cmd])
                self.assertEqual(list(scratch.iterdir()), [])
                for key, value in previous.items():
                    self.assertEqual(os.environ[key], value)
                os.environ["OSRSKIT_SCRATCH"] = str(cache / "unsafe")
                config.path.cache_clear()
                with self.assertRaisesRegex(ValueError, "outside"):
                    with files.native_scratch():
                        self.fail("scratch inside the reference cache")
                self.assertFalse((cache / "unsafe").exists())


if __name__ == "__main__":
    unittest.main()
