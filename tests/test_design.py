"""Regression tests for template and code-rendering design changes."""
import hashlib
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from shutil import copytree
from unittest.mock import patch

import build


class DesignTest(unittest.TestCase):
    def test_google_verification_file_survives_build(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "posts").mkdir()
            (root / "verification").mkdir()
            copytree(Path(build.__file__).resolve().parent / "assets", root / "assets")
            name = "google0123456789abcdef.html"
            content = f"google-site-verification: {name}\n"
            (root / "verification" / name).write_text(content)
            with patch.multiple(build, ROOT=root, OUT=root/"_site", DOCS=root/"docs", TRANSLATIONS=root/"translations"), patch.dict(os.environ, {"BLOG_NO_TRANSLATE":"1"}):
                build.build()
            self.assertEqual((root/"docs"/name).read_text(), content)
            self.assertNotIn(name, (root/"docs/sitemap.xml").read_text())

    def test_versioned_asset_urls(self):
        output = build.page("t", "d", build.BASE + "/test.html", "<p>safe</p>")
        root = Path(build.__file__).resolve().parent / "assets"
        for name in ("style.css", "lang.js"):
            version = hashlib.sha256((root / name).read_bytes()).hexdigest()[:12]
            self.assertIn(f"assets/{name}?v={version}", output)

    def test_i18n_script_data_does_not_close_script(self):
        title = '</script><script>alert(1)</script>&'
        rendered = build.page(title, "description", build.BASE + "/test.html", "<p>safe</p>")
        config = re.search(r"window\.__BLOG_I18N__ = (.*?);</script>", rendered).group(1)
        self.assertNotIn("<", config)
        self.assertNotIn("&", config)
        self.assertEqual(json.loads(config)["titleJa"], title)

    def test_markdown_link_url_allowlist(self):
        for url in ("javascript:alert%281%29", "data:text/html,test", "file:///etc/passwd", "%6aavascript%3aalert", "//example.com/a", "https://user:pass@example.com"):
            with self.subTest(url=url):
                self.assertNotIn('href=', build.inline(f"[click]({url})"))
                self.assertNotIn('src=', build.inline(f"![alt]({url})"))
        self.assertIn('href="https://example.org/a?q=x&amp;b=1"', build.inline("[safe](https://example.org/a?q=x&b=1)"))
        self.assertIn('href="../about.html#bio"', build.inline("[safe](../about.html#bio)"))
        self.assertIn('<code>[a](javascript:evil)</code>', build.inline("`[a](javascript:evil)`"))
        self.assertNotIn('onclick=', build.inline('[bad](https://example.org/" onmouseover="evil)'))

    def test_date_and_tag_are_validated(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "example.md"
            for meta in ('date: 2026-99-12', 'date: 2026-12-23" onmouseover="x', 'tags: ../outside'):
                p.write_text(f"---\n{meta}\n---\n本文", encoding="utf-8")
                with self.subTest(meta=meta), self.assertRaises(ValueError):
                    build.parse_post(p)

    def test_fenced_code_preserves_indentation_and_escapes_html(self):
        fence = chr(96) * 3
        rendered = build.md_to_html(
            "Intro\n\n" + fence + "python\nif x < y:\n    print('<script>')\n"
            + fence + "\n\nAfter"
        )
        self.assertIn('<pre tabindex="0"><code class="language-python">', rendered)
        self.assertIn("if x &lt; y:\n    print(&#x27;&lt;script&gt;&#x27;)", rendered)
        self.assertTrue(rendered.endswith("<p>After</p>"))

    def test_longer_fences_and_unclosed_fence(self):
        fence = chr(96) * 3
        longer = fence + chr(96)
        self.assertEqual(
            build.md_to_html(longer + "md\n" + fence + "\n" + longer),
            '<pre tabindex="0"><code class="language-md">' + fence + "</code></pre>",
        )
        self.assertEqual(
            build.md_to_html(fence + "\n  a\n"),
            '<pre tabindex="0"><code>  a</code></pre>',
        )

    def test_tilde_fence_and_unsafe_language(self):
        self.assertIn(
            '<code class="language-python">print(123)</code>',
            build.md_to_html("~~~python\nprint(123)\n~~~"),
        )
        fence = chr(96) * 3
        self.assertEqual(
            build.md_to_html(fence + '\"><img onerror=alert(1)>\nx\n' + fence),
            '<pre tabindex="0"><code>x</code></pre>',
        )

    def test_translation_does_not_translate_nested_fenced_code(self):
        fence = chr(96) * 3
        lines = [fence + chr(96) + "md", fence, "コード内の日本語", fence + chr(96), "外の日本語"]
        with patch.object(build, "translate_text", return_value="Translated") as translate:
            self.assertEqual(
                build.translate_markdown("\n".join(lines)).splitlines(),
                lines[:-1] + ["Translated"],
            )
            translate.assert_called_once_with("外の日本語")

    def test_build_home_and_article_without_external_translation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "posts").mkdir()
            copytree(Path(build.__file__).resolve().parent / "assets", root / "assets")
            fence = chr(96) * 3
            (root / "posts/example.md").write_text(
                "---\ntitle: 日本語のテスト\ndate: 2026-12-23\ntags: Python\n---\n\n"
                + fence + "python\nprint(1)\n" + fence,
                encoding="utf-8",
            )
            (root / "posts/example.en.md").write_text(
                "---\ntitle: English test\ndate: 2026-12-23\ntags: Python\n---\n\nEnglish",
                encoding="utf-8",
            )
            with patch.multiple(
                build, ROOT=root, OUT=root / "_site", DOCS=root / "docs",
                TRANSLATIONS=root / "translations"
            ), patch.dict(os.environ, {"BLOG_NO_TRANSLATE": "1"}):
                build.build()
            home = (root / "docs/index.html").read_text(encoding="utf-8")
            post = (root / "docs/posts/example.html").read_text(encoding="utf-8")
            self.assertEqual(home.count("<h1"), 1)
            self.assertIn("ミニマリストエンジニアのブログ", home)
            self.assertIn('href="posts/example.html"', home)
            self.assertIn('href="tags/Python.html"', home)
            self.assertIn('<pre tabindex="0"><code class="language-python">print(1)</code></pre>', post)
            self.assertEqual((root / "docs/assets/style.css").read_bytes(),
                             (root / "assets/style.css").read_bytes())


if __name__ == "__main__":
    unittest.main()
