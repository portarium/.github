import json
import os
import runpy
import tempfile
import unittest
from pathlib import Path

pages = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/prepare-pages.py"))
prepare = pages["prepare"]
URL = "https://portarium.github.io/example-web"


class TestPages(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        self.site = Path("out/site")
        self.site.mkdir(parents=True)
        self.index = self.site / "index.html"
        self.index.write_text("<title>Example</title>")
        self.preview = pages["PREVIEW"]
        self.preview.parent.mkdir()
        self.preview.write_bytes((pages["ASSETS"] / "portarium.png").read_bytes())

    def test_implicit_head(self):
        self.index.write_text('<title>Game</title><meta property="og:image" content="old">'
                              '<link rel="canonical" href="old"><link rel="icon" href="game.ico">')
        prepare(self.site, URL)
        html = self.index.read_text()
        self.assertNotIn("old", html)
        self.assertIn('href="game.ico"', html)
        self.assertEqual(html.count('rel="icon"'), 1)
        self.assertEqual(html.count('property="og:image"'), 1)
        self.assertIn(URL + "/social-preview.png", html)
        self.assertIn('property="og:image:width" content="512"', html)
        self.assertEqual(self.preview.read_bytes(), (self.site / self.preview.name).read_bytes())

    def test_minified_shell(self):
        script = """<script>let s = '<meta property="og:title" content="old">'</script>"""
        self.index.write_text("<!doctypehtml><html><head><title>A &amp; B</title>" + script)
        config = pages["CONFIG"]
        config.parent.mkdir()
        config.write_text(json.dumps({"description": 'Play "A" & <B>'}))
        prepare(self.site, URL + "/")
        html = self.index.read_text()
        self.assertIn(script, html)
        self.assertIn('content="A &amp; B"', html)
        self.assertIn('Play &quot;A&quot; &amp; &lt;B&gt;', html)
        self.assertTrue((self.site / "portarium.svg").is_file())

    def test_workers(self):
        for filename, prefix in [("sw.js", "CACHE = PREFIX +"), ("isolation.js", "build =")]:
            worker = self.site / filename
            worker.write_text(f"const {prefix} 'original';")
            prepare(self.site, URL)
            first = worker.read_text()
            self.assertIn("original-page-", first)
            prepare(self.site, URL)
            self.assertEqual(first, worker.read_text())
            prepare(self.site, URL + "/new")
            self.assertNotEqual(first, worker.read_text())
            worker.unlink()

    def test_fail_closed(self):
        for path, url in [(".", URL), ("../tmp", URL), (self.site, "invalid")]:
            with self.assertRaises(ValueError):
                prepare(path, url)
        (self.site / "sw.js").write_text("unknown format")
        with self.assertRaisesRegex(ValueError, "cache declaration"):
            prepare(self.site, URL)
        self.assertEqual(self.index.read_text(), "<title>Example</title>")

    def test_missing_inputs(self):
        self.index.write_text("<body>Oops</body>")
        with self.assertRaisesRegex(ValueError, "title"):
            prepare(self.site, URL)
        self.preview.write_text("invalid")
        with self.assertRaisesRegex(ValueError, "PNG"):
            prepare(self.site, URL)
