#!/usr/bin/env python3
"""Markdown記事からブログを生成する（標準ライブラリのみ）。

使い方: python3 build.py  -> _site/ に生成
記事: posts/*.md（frontmatter: title / chapter / date / description）
"""
import html
import json
import re
import shutil
from datetime import date
from email.utils import format_datetime
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
BASE = "https://nebourocket.github.io/nebourocket_blog"
SITE_NAME = "少なく持って、深く進む"
TAGLINE = "寝坊ロケットのブログ。暮らし・体・研究・作ることの記録です。"
DESCRIPTION = ("ミニマリストエンジニアで筋トレと海・宇宙が好きな大学院生、寝坊ロケットのブログ。"
               "暮らしを整えること、体を整えること、研究と書くこと、作ることについて、章立てで少しずつ書いていきます。")
CHAPTERS = [
    ("暮らしを整える", "ミニマリズムと、少なく持つ暮らしのこと。"),
    ("体を整える", "筋トレと、海・空・宇宙のこと。"),
    ("研究と書くこと", "大学院での研究と、本や記事を書くこと。"),
    ("作ること", "Webアプリやツールを作ること。"),
]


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
    plain = re.sub(r"[#>*`\-]", "", body)
    return {
        "slug": path.stem,
        "title": meta.get("title", path.stem),
        "chapter": meta.get("chapter", CHAPTERS[0][0]),
        "date": meta.get("date", date.today().isoformat()),
        "description": meta.get("description", plain.replace("\n", " ")[:110]),
        "body": body,
        "minutes": max(1, -(-len(plain) // 500)),
    }


def inline(s):
    s = html.escape(s)
    s = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r'<img src="\2" alt="\1" loading="lazy">', s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s


def md_to_html(md):
    out, para, lst = [], [], None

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
        line = line.rstrip()
        if not line.strip():
            flush()
        elif m := re.match(r"(#{2,4})\s+(.*)", line):
            flush()
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>")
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
    flush()
    return "\n".join(out)


def head(title, desc, url, og_type="website", extra=""):
    return f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="ja_JP">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{html.escape(title)}">
<meta name="twitter:description" content="{html.escape(desc)}">
<link rel="alternate" type="application/rss+xml" title="{SITE_NAME} RSS" href="{BASE}/feed.xml">
{extra}"""


def page(title, desc, url, main, css="assets/style.css", og_type="website", extra=""):
    root = "" if css.startswith("assets") else "../"
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
{head(title, desc, url, og_type, extra)}
<link rel="stylesheet" href="{css}">
</head>
<body>
<div class="wrap">
<header class="site">
<p class="blog-title"><a href="{root or './'}">{SITE_NAME}</a></p>
<p class="tagline">{TAGLINE}</p>
</header>
<nav class="site" aria-label="サイト内ナビゲーション">
<a href="{root or './'}">トップ</a><a href="{root}about.html">このブログについて</a><a href="{root}feed.xml">RSS</a><a href="https://note.com/nebourocket">note</a>
</nav>
<main>
{main}
</main>
<footer class="site">
<p><a href="{root}about.html">このブログについて</a><a href="https://note.com/nebourocket">note</a><a href="{root}feed.xml">RSS</a></p>
<p>&copy; 寝坊ロケット</p>
</footer>
</div>
</body>
</html>
"""


def build():
    posts = [parse_post(p) for p in sorted((ROOT / "posts").glob("*.md"))
             if not p.name.startswith("_")]
    posts.sort(key=lambda p: (p["date"], p["slug"]))
    for i, p in enumerate(posts, 1):
        p["num"] = i
        p["url"] = f"{BASE}/posts/{p['slug']}.html"

    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "posts").mkdir(parents=True)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    (OUT / ".nojekyll").write_text("")

    # トップ: 章立て＋番号付き一覧
    sections = []
    for idx, (name, desc) in enumerate(CHAPTERS, 1):
        items = [p for p in posts if p["chapter"] == name]
        if items:
            lis = "".join(
                f'<li><span class="num">{p["num"]:03d}</span>'
                f'<span class="title"><a href="posts/{p["slug"]}.html">{html.escape(p["title"])}</a></span>'
                f'<span class="meta">約{p["minutes"]}分</span></li>' for p in items)
            body = f'<ol class="posts">{lis}</ol>'
        else:
            body = '<p class="empty">準備中です。</p>'
        sections.append(f'<section aria-labelledby="ch{idx}">\n'
                        f'<h2 class="chapter" id="ch{idx}">第{idx}章　{name}</h2>\n'
                        f'<p class="chapter-desc">{desc}</p>\n{body}\n</section>')
    intro = ("<p class=\"intro\">持ち物を少なくして、考える余白を増やす。筋トレで体を整えて、"
             "海や空を眺めて頭を空っぽにする。大学院で研究をしながら、本や記事を書いて、"
             "小さなWebアプリを作る。そんな日常を、章立てで少しずつ書いていくブログです。</p>")
    ld = ('<script type="application/ld+json">'
          f'{{"@context":"https://schema.org","@type":"Blog","name":"{SITE_NAME}",'
          f'"url":"{BASE}/","inLanguage":"ja","author":{{"@type":"Person","name":"寝坊ロケット"}}}}'
          '</script>')
    (OUT / "index.html").write_text(
        page(f"{SITE_NAME}｜寝坊ロケットのブログ", DESCRIPTION, f"{BASE}/",
             intro + "\n" + "\n".join(sections), extra=ld), encoding="utf-8")

    # 記事ページ
    for i, p in enumerate(posts):
        prev_p = posts[i - 1] if i > 0 else None
        next_p = posts[i + 1] if i + 1 < len(posts) else None
        pager = '<nav class="pager" aria-label="前後の記事">'
        pager += (f'<a href="{prev_p["slug"]}.html">&larr; {prev_p["num"]:03d} {html.escape(prev_p["title"])}</a>'
                  if prev_p else "<span></span>")
        pager += (f'<a href="{next_p["slug"]}.html">{next_p["num"]:03d} {html.escape(next_p["title"])} &rarr;</a>'
                  if next_p else "<span></span>")
        pager += "</nav>"
        related = [q for q in posts if q is not p and q["chapter"] == p["chapter"]][-3:]
        rel = ""
        if related:
            rel = ('<aside class="related"><h2>同じ章の記事</h2><ul>' + "".join(
                f'<li><a href="{q["slug"]}.html">{q["num"]:03d} {html.escape(q["title"])}</a></li>'
                for q in related) + "</ul></aside>")
        ld = ('<script type="application/ld+json">'
              f'{{"@context":"https://schema.org","@type":"BlogPosting",'
              f'"headline":{json.dumps(p["title"], ensure_ascii=False)},'
              f'"datePublished":"{p["date"]}","inLanguage":"ja","url":"{p["url"]}",'
              f'"author":{{"@type":"Person","name":"寝坊ロケット"}},'
              f'"isPartOf":{{"@type":"Blog","name":"{SITE_NAME}","url":"{BASE}/"}}}}'
              '</script>\n'
              '<script type="application/ld+json">'
              f'{{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":['
              f'{{"@type":"ListItem","position":1,"name":"トップ","item":"{BASE}/"}},'
              f'{{"@type":"ListItem","position":2,"name":"{p["chapter"]}","item":"{BASE}/"}},'
              f'{{"@type":"ListItem","position":3,"name":{json.dumps(p["title"], ensure_ascii=False)},"item":"{p["url"]}"}}]}}'
              '</script>')
        main = f"""<nav class="breadcrumb" aria-label="パンくずリスト"><a href="../">トップ</a> &gt; {html.escape(p["chapter"])} &gt; {p["num"]:03d}</nav>
<article>
<h1>{html.escape(p["title"])}</h1>
<p class="meta">{p["num"]:03d}｜{html.escape(p["chapter"])}｜<time datetime="{p["date"]}">{p["date"]}</time>｜読了時間 約{p["minutes"]}分</p>
{md_to_html(p["body"])}
</article>
{rel}
{pager}
<aside class="related"><h2>ほかの場所</h2><ul>
<li><a href="https://note.com/nebourocket">note</a>：日々の記事や有料記事はこちら</li>
<li>Kindle本『データエンジニアの本』全3巻を出版しています</li>
</ul></aside>"""
        (OUT / "posts" / f"{p['slug']}.html").write_text(
            page(f"{p['title']}｜{SITE_NAME}", p["description"], p["url"], main,
                 css="../assets/style.css", og_type="article", extra=ld), encoding="utf-8")

    # about
    about_src = ROOT / "about.md"
    about_body = md_to_html(about_src.read_text(encoding="utf-8")) if about_src.exists() else ""
    ld = ('<script type="application/ld+json">'
          f'{{"@context":"https://schema.org","@type":"AboutPage","name":"このブログについて",'
          f'"url":"{BASE}/about.html","inLanguage":"ja",'
          f'"author":{{"@type":"Person","name":"寝坊ロケット"}}}}</script>')
    (OUT / "about.html").write_text(page(
        f"このブログについて｜{SITE_NAME}",
        "ブログ「少なく持って、深く進む」と筆者・寝坊ロケットについて。",
        f"{BASE}/about.html",
        '<nav class="breadcrumb" aria-label="パンくずリスト"><a href="./">トップ</a> &gt; このブログについて</nav>\n'
        f"<article><h1>このブログについて</h1>\n{about_body}</article>", extra=ld), encoding="utf-8")

    # sitemap / robots / RSS
    today = date.today().isoformat()
    urls = [(f"{BASE}/", today), (f"{BASE}/about.html", today)] + \
           [(p["url"], p["date"]) for p in posts]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        "".join(f"<url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) +
        "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    items = ""
    for p in reversed(posts):
        dt = datetime.fromisoformat(p["date"]).replace(tzinfo=timezone.utc)
        items += (f"<item><title>{html.escape(p['title'])}</title><link>{p['url']}</link>"
                  f"<guid>{p['url']}</guid><pubDate>{format_datetime(dt)}</pubDate>"
                  f"<description>{html.escape(p['description'])}</description></item>\n")
    (OUT / "feed.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
        f"<title>{SITE_NAME}</title><link>{BASE}/</link>"
        f"<description>{html.escape(DESCRIPTION)}</description><language>ja</language>\n"
        f"{items}</channel></rss>\n", encoding="utf-8")
    print(f"built {len(posts)} posts -> {OUT}")


if __name__ == "__main__":
    build()
