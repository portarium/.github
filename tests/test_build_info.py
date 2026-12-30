import json
import os
import subprocess
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from scripts.build_info import write_build_info


class VersionTests(unittest.TestCase):
    def test_port_version(self):
        with tempfile.TemporaryDirectory() as root:
            self.addCleanup(os.chdir, Path.cwd())
            os.chdir(root)

            def git(*args):
                return subprocess.check_output(["git", *args], text=True).strip()

            def info():
                write_build_info(".", "test/my-port", "master", "7.0.5")
                return json.loads(Path("build.json").read_text())

            git("init", "-q", "-b", "master")
            git("config", "commit.gpgsign", "false")
            git("config", "tag.gpgsign", "false")
            git("config", "user.email", "test@example.org")
            git("config", "user.name", "Test")
            git("commit", "--allow-empty", "-m", "initial")
            git("tag", "v1.11.9-web.4")
            result = info()
            self.assertEqual(result["project"], "my-port")
            self.assertEqual(result["branch"], "master")
            self.assertEqual(result["emscripten"], "7.0.5")
            self.assertEqual(result["version"], git("rev-parse", "--short=8", "HEAD"))
            datetime.strptime(result["built_at"], "%Y-%m-%dT%H:%M:%SZ")

            git("tag", "web-v0.1.0")
            self.assertEqual(info()["version"], "web-v0.1.0")
            git("commit", "--allow-empty", "-m", "update")
            git("tag", "v2.0.0")
            result = info()
            self.assertEqual(result["version"], "web-v0.1.0-1-g" + result["commit"])
