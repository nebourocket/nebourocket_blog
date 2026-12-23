#!/usr/bin/env python3
"""Markdown記事からブログを生成する（標準ライブラリのみ）。

使い方: python3 build.py  -> _site/ と docs/ に生成
記事: posts/*.md（frontmatterは title / date / tags / description、全部省略可）
"""
import hashlib
import html
import json
import os
import re
import shutil
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import quote
from seo import (absolute_url, head_metadata, home_graph, article_graph, about_graph, json_ld, sitemap_xml)

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
DOCS = ROOT / "docs"
BASE = "https://nebourocket.is-a.dev/nebourocket_blog"
SITE_NAME = "南の島をめざすミニマリストエンジニアの波待ちブログ | 寝坊ロケット"
TAGLINE = "少なく持って、筋トレして、波を待つ。南の島でのんびり暮らす日を目指すエンジニアの記録です。"
DESCRIPTION = ("南の島をめざすミニマリストエンジニアの波待ちブログ | 寝坊ロケット。ミニマリストとシンプリストの間で彷徨うエンジニアの記録。"
               "南国の島でのんびり暮らす目標を叶えるまでの物語。暮らし・筋トレ・研究・作ることを、"
               "思いついたときに少しずつ書いていきます。")
SITE_NAME_EN = "Waiting for Waves: A Minimalist Engineer's Blog Toward a Southern Island | Nebou Rocket"
TAGLINE_EN = "Own less, train hard, wait for the waves. Notes from an engineer dreaming of a slow life on a southern island."
DESCRIPTION_EN = ("Waiting for Waves: A Minimalist Engineer's Blog Toward a Southern Island | Nebou Rocket. "
                  "Notes on minimal living, training, research, and making things, on the way to a slow life on a southern island.")


def i18n_attrs(ja, en):
    """日英切り替え用属性（assets/lang.js が textContent を差し替える）"""
    return f'data-ja="{html.escape(ja, quote=True)}" data-en="{html.escape(en, quote=True)}"' 


def parse_post(path):
    text = path.read_text(encoding="utf-8")
    meta, body = {}, text
    if text.startswith("---"):
        head, _, body = text[3:].partition("\n---")
        for line in head.strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"').strip("'")
    body = body.strip()
    # frontmatterが無ければ最初の # 見出しをタイトルにする
    title = meta.get("title")
    if not title:
        m = re.match(r"#\s+(.+)", body)
        if m:
            title = m.group(1).strip()
            body = body[m.end():].strip()
        else:
            title = path.stem.replace("-", " ")
    tags = [t.strip() for t in re.split(r"[,、]", meta.get("tags", "")) if t.strip()]
    for tag in tags:
        if tag in {".", ".."} or any(c in '<>:"/\\|?*' or ord(c) < 32 for c in tag):
            raise ValueError("Invalid tag filename")
    for key in ("date", "updated"):
        if key in meta and (not re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta[key]) or date.fromisoformat(meta[key]).isoformat() != meta[key]):
            raise ValueError("Expected date/updated in YYYY-MM-DD format")
    plain = re.sub(r"!?\[([^\]]*)\]\([^)]+\)", r"\1", body)
    plain = re.sub(r"[#>*`\-]", "", plain)
    return {
        "slug": path.stem,
        "lang": "en" if path.stem.endswith(".en") else "ja",
        "title": title,
        "date": meta.get("date", date.today().isoformat()),
        "published": meta.get("date"),
        "modified": meta.get("updated"),
        "tags": tags,
        "description": meta.get("description", plain.replace("\n", " ")[:110]),
        "body": body,
        "minutes": max(1, -(-len(plain) // 500)),
    }


# ---- 日本語記事の自動英訳 -------------------------------------------------
# 日本語で書くだけで英語版を用意する。翻訳結果は translations/<slug>.en.json
# にキャッシュし、原文が変わったときだけ訳し直す。posts/<slug>.en.md が
# あればそちらを優先する（手で直したいときは .en.md を置く）。
# 翻訳APIはキー不要の無料エンドポイント（Google翻訳 -> MyMemory の順）。
# どちらも失敗したら英語表示も日本語のまま（フォールバック）で、次回ビルドで再試行。
TRANSLATIONS = ROOT / "translations"


def _translate_chunk(text):
    """1チャンクを英訳する。失敗したら None。"""
    if not re.search(r"[ぁ-んァ-ヶ一-龠]", text):
        return text  # 日本語が無ければそのまま
    # 1) Google翻訳（キー不要）
    try:
        q = urllib.parse.urlencode(
            {"client": "gtx", "sl": "ja", "tl": "en", "dt": "t", "q": text})
        req = urllib.request.Request(
            "https://translate.googleapis.com/translate_a/single?" + q,
            headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read().decode("utf-8"))
        out = "".join(seg[0] for seg in data[0] if seg and seg[0])
        if out.strip():
            return out
    except Exception:
        pass
    # 2) MyMemory（キー不要、短い文向け）
    if len(text) <= 450:
        try:
            q = urllib.parse.urlencode({"q": text, "langpair": "ja|en"})
            with urllib.request.urlopen(
                    "https://api.mymemory.translated.net/get?" + q, timeout=15) as r:
                data = json.loads(r.read().decode("utf-8"))
            out = data.get("responseData", {}).get("translatedText", "")
            if out.strip() and "QUERY LENGTH LIMIT" not in out:
                return out
        except Exception:
            pass
    return None


def translate_text(text):
    """文ごとに区切って英訳する。1つでも失敗したら None。"""
    text = text.strip()
    if not text:
        return text
    # URL・画像・インラインコードは訳さずに守る
    protected = []

    def protect(m):
        protected.append(m.group(0))
        return f"⟦{len(protected) - 1}⟧"

    text = re.sub(r"!\[[^\]]*\]\([^)]+\)", protect, text)          # 画像
    urls = re.findall(r"\[[^\]]+\]\(([^)]+)\)", text)              # リンク先URLを覚える
    text = re.sub(r"(\[[^\]]+\])\([^)]+\)", r"\1⟦URL⟧", text)
    text = re.sub(r"`[^`]+`", protect, text)                       # インラインコード
    text = re.sub(r"https?://\S+", protect, text)                  # 裸URL

    # 文単位に分けて1200字以内のチャンクにする
    sentences = re.split(r"(?<=[。！？])\s*", text)
    chunks, cur = [], ""
    for s in sentences:
        if len(cur) + len(s) > 1200 and cur:
            chunks.append(cur)
            cur = s
        else:
            cur += s
    if cur:
        chunks.append(cur)

    out_chunks = []
    for chunk in chunks:
        translated = _translate_chunk(chunk)
        if translated is None:
            return None
        out_chunks.append(translated)
    out = " ".join(out_chunks)
    # リンク先URLを戻す
    for url in urls:
        out = out.replace("⟦URL⟧", f"({url})", 1)
    out = out.replace("⟦URL⟧", "")
    for i, original in enumerate(protected):
        out = out.replace(f"⟦{i}⟧", original)
    return out.strip()


def code_fence_open(line):
    """Markdownのコードフェンスを認識し、区切りと情報文字列を返す。"""
    m = re.fullmatch(r" {0,3}(`{3,}|~{3,})(.*)", line)
    if m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
        return m
    return None


def code_fence_close(line, fence):
    return re.fullmatch(r" {0,3}" + re.escape(fence[0]) + r"{" + str(len(fence)) + r",}[ \t]*", line) is not None


def translate_markdown(md):
    """Markdownの構造（見出し・リスト・引用・コード）を保ったまま英訳する。"""
    out, para, fence = [], [], None

    def flush_para():
        if para:
            translated = translate_text("".join(para))
            if translated is None:
                raise RuntimeError("translation failed")
            out.append(translated)
            para.clear()

    for line in md.splitlines():
        stripped = line.strip()
        if fence is not None:
            out.append(line)
            if code_fence_close(line, fence):
                fence = None
            continue
        if opening := code_fence_open(line):
            flush_para()
            fence = opening.group(1)
            out.append(line)
            continue
        if not stripped:
            flush_para()
            out.append("")
            continue
        m = re.match(r"(#{1,6}\s+|[-*]\s+|\d+\.\s+|>\s+)(.*)", stripped)
        if m:
            flush_para()
            translated = translate_text(m.group(2))
            if translated is None:
                raise RuntimeError("translation failed")
            out.append(m.group(1) + translated)
        elif re.match(r"---+$", stripped):
            flush_para()
            out.append(line)
        else:
            para.append(stripped)
    flush_para()
    return "\n".join(out).strip()


def english_version(post, en_posts):
    """記事の英語版 {title, description, body} を返す。無理なら None。"""
    base = post["slug"]
    if base in en_posts:  # 手書きの .en.md を最優先
        e = en_posts[base]
        return {"title": e["title"], "description": e["description"], "body": e["body"]}
    if post["lang"] == "en":
        return {"title": post["title"], "description": post["description"],
                "body": post["body"]}
    digest = hashlib.sha256(
        (post["title"] + "\n" + post["description"] + "\n" + post["body"])
        .encode("utf-8")).hexdigest()
    cache_file = TRANSLATIONS / f"{base}.en.json"
    if cache_file.exists():
        try:
            cache = json.loads(cache_file.read_text(encoding="utf-8"))
            if cache.get("source_hash") == digest:
                return cache
        except Exception:
            pass
    if os.environ.get("BLOG_NO_TRANSLATE"):
        return None
    try:
        title = translate_text(post["title"])
        description = translate_text(post["description"])
        body = translate_markdown(post["body"])
        if title is None or description is None:
            return None
    except Exception:
        return None
    result = {"source_hash": digest, "title": title,
              "description": description, "body": body}
    TRANSLATIONS.mkdir(exist_ok=True)
    cache_file.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                          encoding="utf-8")
    print(f"translated: {base}")
    return result


def safe_markdown_url(value, *, image=False):
    """Accept ordinary HTTP(S), same-site relative paths and fragments; reject active URLs."""
    if not value or any(c.isspace() or ord(c) < 32 or ord(c) == 127 or c == "\\" for c in value):
        return None
    try:
        parsed = urllib.parse.urlsplit(value)
        decoded = urllib.parse.unquote(value)
        decoded_parts = urllib.parse.urlsplit(decoded)
        if any(ord(c) < 32 or ord(c) == 127 or c == "\\" for c in decoded):
            return None
        if parsed.scheme:
            if parsed.scheme.lower() not in {"https", "http"} or not parsed.hostname or parsed.username is not None or parsed.password is not None:
                return None
            _ = parsed.port
        elif parsed.netloc or decoded_parts.scheme or decoded_parts.netloc or decoded.startswith("//"):
            return None
        return html.escape(value, quote=True)
    except ValueError:
        return None


def inline(s):
    # Tokenize before escaping so later substitutions cannot modify generated attributes.
    token = re.compile(r"(!?\[([^\]]*)\]\(([^)\n]+)\)|`([^`\n]+)`|\*\*([^*\n]+)\*\*)")
    out, pos = [], 0
    for m in token.finditer(s):
        out.append(html.escape(s[pos:m.start()]))
        if m.group(3) is not None:
            image = m.group(1).startswith("!")
            url = safe_markdown_url(m.group(3), image=image)
            label = html.escape(m.group(2), quote=True)
            if url is None:
                out.append(html.escape(m.group(0)))
            elif image:
                out.append(f'<img src="{url}" alt="{label}" loading="lazy">')
            else:
                out.append(f'<a href="{url}">{label}</a>')
        elif m.group(4) is not None:
            out.append(f'<code>{html.escape(m.group(4))}</code>')
        else:
            out.append(f'<strong>{html.escape(m.group(5))}</strong>')
        pos = m.end()
    out.append(html.escape(s[pos:]))
    return "".join(out)


def md_to_html(md):
    out, para, lst = [], [], None
    fence, code_lines, code_language = None, [], ""

    def flush_code():
        nonlocal fence, code_lines, code_language
        language = f' class="language-{code_language}"' if code_language else ""
        code = html.escape("\n".join(code_lines))
        out.append(f'<pre tabindex="0"><code{language}>{code}</code></pre>')
        fence, code_lines, code_language = None, [], ""

    def flush():
        nonlocal para, lst
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para = []
        if lst:
            tag, items = lst
            out.append(f"<{tag}>" + "".join(f"<li>{inline(i)}</li>" for i in items) + f"</{tag}>")
            lst = None

    for line in md.splitlines():
        if fence is not None:
            if code_fence_close(line, fence):
                flush_code()
            else:
                code_lines.append(line)
            continue
        if opening := code_fence_open(line):
            flush()
            fence = opening.group(1)
            info = opening.group(2).strip().split(maxsplit=1)
            code_language = info[0] if info and re.fullmatch(r"[A-Za-z0-9_.+-]+", info[0]) else ""
            continue
        line = line.rstrip()
        if not line.strip():
            flush()
        elif m := re.match(r"(#{2,4})\s+(.*)", line):
            flush()
            out.append(f"<h{len(m.group(1))}>{inline(m.group(2))}</h{len(m.group(1))}>")
        elif re.match(r"---+$", line.strip()):
            flush(); out.append("<hr>")
        elif line.startswith("> "):
            flush(); out.append(f"<blockquote><p>{inline(line[2:])}</p></blockquote>")
        elif m := re.match(r"[-*]\s+(.*)", line):
            if not lst or lst[0] != "ul":
                flush(); lst = ("ul", [])
            lst[1].append(m.group(1))
        elif m := re.match(r"\d+\.\s+(.*)", line):
            if not lst or lst[0] != "ol":
                flush(); lst = ("ol", [])
            lst[1].append(m.group(1))
        else:
            if lst:
                flush()
            para.append(line.strip())
    if fence is not None:
        flush_code()
    flush()
    return "\n".join(out)


FAVICON = ("data:image/svg+xml," + quote(
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'>"
    "<rect width='100' height='100' fill='#111'/>"
    "<circle cx='50' cy='50' r='10' fill='#e6e6e6'/>"
    "</svg>"))


def head(title, desc, url, og_type="website", extra="", title_en=None, desc_en=None,
         published=None, modified=None):
    return head_metadata(title, desc, url, SITE_NAME, BASE, og_type=og_type,
                         published=published, modified=modified,
                         image=absolute_url(BASE, "assets/social-card.png"),
                         image_alt="寝坊ロケットのブログ") + "\n" + extra


def page(title, desc, url, main, depth=0, og_type="website", extra="", narrow=False,
         title_en=None, desc_en=None, published=None, modified=None):
    root = "../" * depth
    home = root or "./"
    css_version = hashlib.sha256((ROOT / "assets/style.css").read_bytes()).hexdigest()[:12]
    js_version = hashlib.sha256((ROOT / "assets/lang.js").read_bytes()).hexdigest()[:12]
    if title_en is None:
        title_en = title.replace(SITE_NAME, SITE_NAME_EN).replace("このブログについて", "About")
    if desc_en is None:
        desc_en = DESCRIPTION_EN if desc == DESCRIPTION else desc
    config = json.dumps({"titleJa": title, "titleEn": title_en, "descJa": desc,
                         "descEn": desc_en, "siteJa": SITE_NAME, "siteEn": SITE_NAME_EN},
                        ensure_ascii=False)
    config = config.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    nav = (f'<a href="{home}" {i18n_attrs("記事", "Posts")}>記事</a>'
           f'<a href="{root}about.html" {i18n_attrs("このブログについて", "About")}>このブログについて</a>'
           '<a href="https://note.com/nebourocket">note</a>'
           f'<a href="{root}feed.xml">RSS</a>')
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
{head(title, desc, url, og_type, extra, title_en, desc_en, published, modified)}
<link rel="stylesheet" href="{root}assets/style.css?v={css_version}">
</head>
<body>
<header class="site">
<div class="wrap">
<button type="button" id="lang-toggle" aria-label="Switch to English">English</button>
<p class="blog-title"><a href="{home}" {i18n_attrs(SITE_NAME, SITE_NAME_EN)}>{SITE_NAME}</a></p>
<p class="tagline" {i18n_attrs(TAGLINE, TAGLINE_EN)}>{TAGLINE}</p>
<nav class="site" aria-label="サイト内ナビゲーション">
{nav}
</nav>
</div>
</header>
<main class="wrap">
{main}
</main>
<footer class="site">
<div class="wrap">
<nav aria-label="フッターナビゲーション">{nav}</nav>
{pixel_surfer()}
<p {i18n_attrs("© 寝坊ロケット", "© Nebou Rocket")}>&copy; 寝坊ロケット</p>
</div>
</footer>
<script>window.__BLOG_I18N__ = {config};</script>
<script src="{root}assets/lang.js?v={js_version}" defer></script>
</body>
</html>
"""

def pixel_surfer():
    """フッター用ドット絵サーファー（外部画像なし・SVGの四角だけで描く）"""
    colors = {"H": "#6b4423", "S": "#f2c79b", "R": "#e4572e", "B": "#2a9d8f", "Y": "#f4d35e"}
    sprite = [
        "....HHH.......",
        "...HSSSH......",
        "....SS........",
        "..SRRRRS......",
        "...RRRR.......",
        "....RR........",
        "...B.B........",
        "..B...B.......",
        ".S.....S......",
        "YYYYYYYYYYYY..",
    ]
    rects = []
    for y, row in enumerate(sprite):
        for x, ch in enumerate(row):
            if ch in colors:
                rects.append(f'<rect x="{18 + x * 2}" y="{y * 2}" width="2" height="2" fill="{colors[ch]}"/>')
    wave = []
    for x in range(0, 96, 4):  # 横に流れる波（2周期分描いてループさせる）
        y = 21 + (2 if (x // 4) % 2 else 0)
        wave.append(f'<rect x="{x - 16}" y="{y}" width="4" height="2" fill="#2a9d8f"/>')
        wave.append(f'<rect x="{x - 16}" y="{y + 3}" width="4" height="2" fill="#1d6f77"/>')
    return ('<div class="pixel-surfer" aria-hidden="true">'
            '<svg viewBox="0 0 64 28" width="160" height="70" shape-rendering="crispEdges">'
            f'<g class="wave">{"".join(wave)}</g>'
            f'<g class="surfer">{"".join(rects)}</g>'
            "</svg></div>")


def quote_segment(value):
    return quote(value, safe="")


def tag_links(tags, depth=0):
    root = "../" * depth
    return "".join(f'<a class="tag" href="{root}tags/{quote_segment(t)}.html">#{html.escape(t)}</a>' for t in tags)


def post_list(posts, depth=0):
    root = "../" * depth
    if not posts:
        return f'<p class="empty" {i18n_attrs("まだ記事がありません。", "No posts yet.")}>まだ記事がありません。</p>'
    lis = []
    for p in posts:
        en = p.get("en") or {}
        en_title = en.get("title", p["title"])
        en_desc = en.get("description", p["description"])
        lis.append(
            f'<li><time datetime="{html.escape(p["date"], quote=True)}">{html.escape(p["date"], quote=True)}</time>'
            f'<span class="title"><a href="{root}posts/{quote_segment(p["slug"])}.html">'
            f'<span data-lang-block="ja">{html.escape(p["title"])}</span>'
            f'<span data-lang-block="en" hidden>{html.escape(en_title)}</span></a></span>'
            f'<p class="excerpt"><span data-lang-block="ja">{html.escape(p["description"][:90])}</span>'
            f'<span data-lang-block="en" hidden>{html.escape(en_desc[:140])}</span></p>'
            f'<span class="tags">{tag_links(p["tags"], depth)}</span></li>')
    return '<ul class="posts">' + "".join(lis) + "</ul>"


def build():
    all_posts = [parse_post(p) for p in sorted((ROOT / "posts").glob("*.md"))
                 if not p.name.startswith("_")]
    # posts/<slug>.en.md は日本語記事の英語版として対にする（別記事にしない）
    en_posts = {p["slug"][:-3]: p for p in all_posts if p["lang"] == "en"}
    posts = [p for p in all_posts if p["lang"] == "ja"]
    # 英語版だけの記事はそのまま記事として出す
    posts += [p for base, p in en_posts.items()
              if base not in {q["slug"] for q in posts}]
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)  # 新しい順
    for p in posts:
        p["en"] = english_version(p, en_posts)
    for p in posts:
        p["url"] = absolute_url(BASE, f"posts/{p['slug']}.html")
    by_tag = defaultdict(list)
    for p in posts:
        for t in p["tags"]:
            by_tag[t].append(p)

    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "posts").mkdir(parents=True)
    (OUT / "tags").mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets")
    (OUT / ".nojekyll").write_text("")

    # Search Consoleの所有権確認ファイルは生成時にも維持する。
    for verification in sorted((ROOT / "verification").glob("google*.html")):
        if not re.fullmatch(r"google[0-9a-f]+\.html", verification.name):
            raise ValueError("Invalid Google verification filename")
        expected = ("google-site-verification: " + verification.name).encode("ascii")
        if verification.read_bytes().strip() != expected:
            raise ValueError("Invalid Google verification contents")
        shutil.copyfile(verification, OUT / verification.name)

    # トップ: 紹介＋タグ＋新しい順の記事一覧
    tag_cloud = ""
    if by_tag:
        counts = Counter({t: len(v) for t, v in by_tag.items()})
        tag_cloud = ('<section class="tagcloud" aria-label="タグ">'
                     + "".join(f'<a class="tag" href="tags/{quote_segment(t)}.html">#{html.escape(t)}'
                               f'<span class="count">{n}</span></a>'
                               for t, n in counts.most_common())
                     + "</section>")
    intro = ('<section class="intro">'
             f'<h1 class="home-heading" {i18n_attrs("ミニマリストエンジニアのブログ", "A minimalist engineer’s blog")}>ミニマリストエンジニアのブログ</h1>'
             '<div data-lang-block="ja">'
             "<p>持ち物は少なく、心はのんびり。<strong>ミニマリストとシンプリストの間</strong>で彷徨いながら、"
             "南国の島で暮らす日を夢見るエンジニアの記録です。</p>"
             "<p>暮らしのこと、筋トレのこと、研究のこと、作ること。"
             "思いついたときに、思いついた分だけ、自由に書いていきます。</p>"
             "</div>"
             '<div data-lang-block="en" hidden>'
             "<p>Own little, live slowly. Notes from an engineer drifting between "
             "<strong>minimalist and simplist</strong>, dreaming of life on a southern island.</p>"
             "<p>Daily life, training, research, and making things — written freely, "
             "whenever something comes to mind.</p>"
             "</div>"
             "</section>")
    ld = json_ld(home_graph(BASE, SITE_NAME, DESCRIPTION))
    (OUT / "index.html").write_text(
        page(SITE_NAME, DESCRIPTION, f"{BASE}/",
             intro + tag_cloud + f'<h2 class="list-head" {i18n_attrs("記事", "Posts")}>記事</h2>' + post_list(posts),
             extra=ld, title_en=SITE_NAME_EN, desc_en=DESCRIPTION_EN), encoding="utf-8")

    # タグページ
    for t, tagged in by_tag.items():
        (OUT / "tags" / f"{t}.html").write_text(page(
            f"#{t}の記事｜{SITE_NAME}", f"タグ「{t}」の記事一覧です。",
            f"{BASE}/tags/{quote_segment(t)}.html",
            f'<nav class="breadcrumb"><a href="../" {i18n_attrs("記事", "Posts")}>記事</a> &gt; #{html.escape(t)}</nav>'
            f'<h1 class="list-head">#{html.escape(t)}</h1>' + post_list(tagged, depth=1),
            depth=1, title_en=f"Posts tagged #{t} | {SITE_NAME_EN}",
            desc_en=f"Posts tagged {t}."), encoding="utf-8")

    # 記事ページ
    for i, p in enumerate(posts):
        newer = posts[i - 1] if i > 0 else None
        older = posts[i + 1] if i + 1 < len(posts) else None
        def bi_title(q):
            en_t = (q.get("en") or {}).get("title", q["title"])
            return (f'<span data-lang-block="ja">{html.escape(q["title"])}</span>'
                    f'<span data-lang-block="en" hidden>{html.escape(en_t)}</span>')

        pager = '<nav class="pager" aria-label="前後の記事">'
        pager += (f'<a href="{quote_segment(older["slug"])}.html">&larr; {bi_title(older)}</a>'
                  if older else "<span></span>")
        pager += (f'<a href="{quote_segment(newer["slug"])}.html">{bi_title(newer)} &rarr;</a>'
                  if newer else "<span></span>")
        pager += "</nav>"
        related = [q for q in posts if q is not p and set(q["tags"]) & set(p["tags"])][:3]
        rel = ""
        if related:
            rel = (f'<aside class="related"><h2 {i18n_attrs("近いテーマの記事", "Related posts")}>近いテーマの記事</h2><ul>' + "".join(
                f'<li><a href="{quote_segment(q["slug"])}.html">{bi_title(q)}</a></li>'
                for q in related) + "</ul></aside>")
        ld = json_ld(article_graph(BASE, SITE_NAME, p["url"], p["title"], p["description"],
                                   published=p.get("published"), modified=p.get("modified"),
                                   language=p["lang"]))
        en = p.get("en") or {"title": p["title"], "description": p["description"],
                              "body": p["body"]}
        meta = (f'<p class="meta"><time datetime="{html.escape(p["date"], quote=True)}">{html.escape(p["date"], quote=True)}</time>'
                f'<span {i18n_attrs(f"｜読了時間 約{p["minutes"]}分", f" | {p["minutes"]} min read")}>'
                f'｜読了時間 約{p["minutes"]}分</span> {tag_links(p["tags"], depth=1)}</p>')
        main = f"""<article>
<div data-lang-block="ja">
<h1>{html.escape(p["title"])}</h1>
{meta}
{md_to_html(p["body"])}
</div>
<div data-lang-block="en" hidden>
<h1>{html.escape(en["title"])}</h1>
{meta}
{md_to_html(en["body"])}
</div>
</article>
{rel}
{pager}"""
        (OUT / "posts" / f"{p['slug']}.html").write_text(
            page(f"{p['title']}｜{SITE_NAME}", p["description"], p["url"], main,
                 depth=1, og_type="article", extra=ld, narrow=True,
                 title_en=f"{en['title']} | {SITE_NAME_EN}",
                 desc_en=en["description"], published=p.get("published"),
                 modified=p.get("modified")), encoding="utf-8")

    # about
    about_src = ROOT / "about.md"
    about_body = md_to_html(about_src.read_text(encoding="utf-8")) if about_src.exists() else ""
    about_en_src = ROOT / "about.en.md"
    about_body_en = md_to_html(about_en_src.read_text(encoding="utf-8")) if about_en_src.exists() else about_body
    ld = json_ld(about_graph(BASE, SITE_NAME))
    (OUT / "about.html").write_text(page(
        f"このブログについて｜{SITE_NAME}",
        "ブログ「南の島をめざすミニマリストエンジニアの波待ちブログ | 寝坊ロケット」と筆者・寝坊ロケットについて。",
        f"{BASE}/about.html",
        (f'<article><h1 {i18n_attrs("このブログについて", "About")}>このブログについて</h1>'
         f'<div data-lang-block="ja">{about_body}</div>'
         f'<div data-lang-block="en" hidden>{about_body_en}</div></article>'),
        extra=ld, narrow=True, title_en=f"About | {SITE_NAME_EN}",
        desc_en=f"About this blog, \"{SITE_NAME_EN}\", and its author, Nebou Rocket."),
        encoding="utf-8")

    # sitemap / robots / RSS
    # Only publish a lastmod when the author supplied a real date; build time is not content time.
    urls = [(absolute_url(BASE), None), (absolute_url(BASE, "about.html"), None)] + \
           [(p["url"], p.get("modified") or p.get("published")) for p in posts] + \
           [(absolute_url(BASE, f"tags/{t}.html"), None) for t in by_tag]
    (OUT / "sitemap.xml").write_text(sitemap_xml(urls), encoding="utf-8")
    (OUT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    items = ""
    for p in posts:
        dt = datetime.fromisoformat(p["date"]).replace(tzinfo=timezone.utc)
        cats = "".join(f"<category>{html.escape(t)}</category>" for t in p["tags"])
        items += (f"<item><title>{html.escape(p['title'])}</title><link>{p['url']}</link>"
                  f"<guid>{p['url']}</guid><pubDate>{format_datetime(dt)}</pubDate>{cats}"
                  f"<description>{html.escape(p['description'])}</description></item>\n")
    (OUT / "feed.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
        f"<title>{SITE_NAME}</title><link>{BASE}/</link>"
        f"<description>{html.escape(DESCRIPTION)}</description><language>ja</language>\n"
        f"{items}</channel></rss>\n", encoding="utf-8")

    # docs/（GitHub Pages配信）へも同じものを置く
    if DOCS.exists():
        shutil.rmtree(DOCS)
    shutil.copytree(OUT, DOCS)
    print(f"built {len(posts)} posts -> {OUT} and {DOCS}")


if __name__ == "__main__":
    build()
