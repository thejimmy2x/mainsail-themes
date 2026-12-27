"""The installer, in a temporary folder. No printer and no extra packages needed.

  python3 -m unittest discover tests
"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEMES = sorted(p.parent.name for p in (ROOT / "themes").glob("*/settings.json"))


def tree(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


class Install(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.config, self.web = Path(self.temp.name, "config"), Path(self.temp.name, "web")
        self.config.mkdir()
        self.web.mkdir()
        (self.web / "index.html").write_text("Mainsail")
        (self.config / "printer.cfg").write_text("[printer]\n")
        self.live = self.config / ".theme"

    def run_it(self, *args, ok=True):
        done = subprocess.run([sys.executable, str(ROOT / "install.py"), *args, "--config", str(self.config), "--web", str(self.web)],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode == 0, ok, done.stdout + done.stderr)
        return done.stdout + done.stderr

    def in_use(self):
        return json.loads((self.live / "settings.json").read_text())["id"]

    def test_every_theme_is_complete(self):
        for theme in THEMES:
            with self.subTest(theme):
                self.run_it(theme)
                self.assertEqual(self.in_use(), theme)
                for sheet in self.live.glob("*.css"):
                    for name in re.findall(r'url\("(?!data:|#)([^"?]+)[^"]*"\)', sheet.read_text(encoding="utf-8")):
                        self.assertTrue((self.live / name).is_file(), f"{sheet.name} uses {name}")
                block = re.search(r"/\* settings:begin \*/.*?/\* settings:end \*/", (self.live / "user.css").read_text(encoding="utf-8"), re.S)
                self.assertIsNotNone(block, "user.css has no settings block")
                for color in json.loads((self.live / "settings.json").read_text(encoding="utf-8"))["colors"]:
                    self.assertIn(color["var"] + ":", block.group())

    def test_settings_survive_an_update_and_a_switch(self):
        self.run_it("crayon")
        with (self.live / "user.css").open("a") as f:
            f.write("/* mine */\n")
        self.run_it("crayon")
        self.assertIn("/* mine */", (self.live / "user.css").read_text())
        self.run_it("tacticool")
        self.assertNotIn("/* mine */", (self.live / "user.css").read_text())
        self.run_it("crayon")
        self.assertIn("/* mine */", (self.live / "user.css").read_text())

    def test_uninstall_puts_an_earlier_theme_back(self):
        self.live.mkdir()
        (self.live / "custom.css").write_text("body{}")
        (self.live / "navi.json").write_text(json.dumps([{"title": "Camera", "href": "/cam"}]))
        before = tree(self.live)
        self.run_it("neon-district")
        self.assertEqual([x["href"] for x in json.loads((self.live / "navi.json").read_text())], ["/cam", "/theme-settings.html"])
        self.run_it("--uninstall")
        self.assertEqual(tree(self.live), before)
        self.assertFalse((self.web / "theme-settings.html").exists())
        self.assertFalse((self.config / ".theme-library").exists())

    def test_printer_config_is_never_touched(self):
        for args in (THEMES[0],), (THEMES[-1],), ("--uninstall",):
            self.run_it(*args)
            self.assertEqual((self.config / "printer.cfg").read_text(), "[printer]\n")

    def test_uninstall_without_a_theme_changes_nothing(self):
        before = tree(self.config)
        self.assertIn("Nothing was changed", self.run_it("--uninstall", ok=False))
        self.assertEqual(tree(self.config), before)


if __name__ == "__main__":
    unittest.main()
