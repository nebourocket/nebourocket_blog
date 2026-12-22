#!/usr/bin/env python3
"""Markdown記事からブログを生成する（標準ライブラリのみ）。

使い方: python3 build.py  -> _site/ と docs/ に生成
記事: posts/*.md（frontmatterは title / date / tags / description、全部省略可）
"""
import html
import json
import re
import shutil
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
DOCS = ROOT / "docs"
BASE = "https://nebourocket.is-a.dev/nebourocket_blog"
SITE_NAME = "少なく持って、深く進む"
TAGLINE = "南国の島でのんびり暮らす日を目指して。寝坊ロケットのブログです。"
DESCRIPTION = ("ミニマリストとシンプリストの間で彷徨うエンジニア、寝坊ロケットのブログ。"
               "南国の島でのんびり暮らす目標を叶えるまでの物語。暮らし・筋トレ・研究・作ることを、"
               "思いついたときに少しずつ書いていきます。")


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
    plain = re.sub(r"[#>*`\-]", "", body)
    return {
        "slug": path.stem,
        "title": title,
        "date": meta.get("date", date.today().isoformat()),
        "tags": tags,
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
    flush()
    return "\n".join(out)


FAVICON = ("data:image/svg+xml," + quote(
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'>"
    "<circle cx='50' cy='50' r='46' fill='#0b3b4f'/>"
    "<path d='M50 18l7 22 23-2-18 15 6 22-18-13-18 13 6-22-18-15 23 2z' fill='#ffb703'/>"
    "<path d='M14 82q12-8 24 0t24 0 24 0' stroke='#2ec4b6' stroke-width='6' fill='none' stroke-linecap='round'/>"
    "</svg>"))


def head(title, desc, url, og_type="website", extra=""):
    return f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
<link rel="icon" href="{FAVICON}">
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


def page(title, desc, url, main, depth=0, og_type="website", extra="", hero="compact", narrow=False):
    root = "../" * depth
    home = root or "./"
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
{head(title, desc, url, og_type, extra)}
<link rel="stylesheet" href="{root}assets/hero.css">
<link rel="stylesheet" href="{root}assets/style.css">
</head>
<body>
<header class="site{"" if hero == "full" else " compact"}">
<div class="hero-inner">
<div class="topbar">
<span class="brand">NEBOU ROCKET<span class="dot">.</span></span>
<nav class="site" aria-label="サイト内ナビゲーション">
<a href="{home}">記事</a><a href="{root}about.html">このブログについて</a><a href="https://note.com/nebourocket">note</a><a href="{root}feed.xml">RSS</a>
</nav>
</div>
<div class="hero-copy">
<span class="hero-kicker">COSMIC ALOHA</span>
<p class="blog-title"><a href="{home}">少なく持って、<br><span class="accent">深く進む</span></a></p>
<p class="tagline">{TAGLINE}</p>
<div class="hero-badges"><span>ミニマリストとシンプリストの間</span><span>南国の島を目指して</span><span>Ride the Unknown</span></div>
</div>
</div>
</header>
<main class="wrap{" narrow" if narrow else ""}">
{main}
</main>
<footer class="site">
<div class="wrap">
<nav aria-label="フッターナビゲーション"><a href="{home}">記事</a><a href="{root}about.html">このブログについて</a><a href="https://note.com/nebourocket">note</a><a href="{root}feed.xml">RSS</a></nav>
<p class="foot-big">Cosmic Aloha <span class="accent">/</span> Ride the Unknown</p>
<p class="foot-note">持ち物は少なく、心はのんびり。波の音を聞きながら書いています。</p>
<p class="copy">&copy; 寝坊ロケット</p>
</div>
</footer>
</body>
</html>
"""


def tag_links(tags, depth=0):
    root = "../" * depth
    return "".join(f'<a class="tag" href="{root}tags/{quote(t)}.html">#{html.escape(t)}</a>' for t in tags)


def post_list(posts, depth=0):
    root = "../" * depth
    if not posts:
        return ('<div class="empty"><span class="big">🌺</span>'
                'まだ記事がありません。<br>波の音を聞きながら、最初の一本を書くところです。</div>')
    lis = []
    for p in posts:
        lis.append(
            f'<li><time datetime="{p["date"]}">{p["date"]}</time>'
            f'<span class="title"><a href="{root}posts/{p["slug"]}.html">{html.escape(p["title"])}</a></span>'
            f'<p class="excerpt">{html.escape(p["description"][:90])}</p>'
            f'<span class="tags">{tag_links(p["tags"], depth)}</span></li>')
    return '<ul class="posts">' + "".join(lis) + "</ul>"


def build():
    posts = [parse_post(p) for p in sorted((ROOT / "posts").glob("*.md"))
             if not p.name.startswith("_")]
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)  # 新しい順
    for p in posts:
        p["url"] = f"{BASE}/posts/{p['slug']}.html"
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

    # トップ: 紹介＋タグ＋新しい順の記事一覧
    tag_cloud = ""
    if by_tag:
        counts = Counter({t: len(v) for t, v in by_tag.items()})
        tag_cloud = ('<section class="tagcloud" aria-label="タグ">'
                     + "".join(f'<a class="tag" href="tags/{quote(t)}.html">#{html.escape(t)}'
                               f'<span class="count">{n}</span></a>'
                               for t, n in counts.most_common())
                     + "</section>")
    intro = ('<section class="intro">'
             "<p>持ち物は少なく、心はのんびり。<strong>ミニマリストとシンプリストの間</strong>で彷徨いながら、"
             "南国の島で暮らす日を夢見るエンジニアの記録です。</p>"
             "<p>暮らしのこと、筋トレのこと、研究のこと、作ること。"
             "思いついたときに、思いついた分だけ、自由に書いていきます。</p>"
             "</section>")
    ld = ('<script type="application/ld+json">'
          f'{{"@context":"https://schema.org","@type":"Blog","name":"{SITE_NAME}",'
          f'"url":"{BASE}/","inLanguage":"ja","author":{{"@type":"Person","name":"寝坊ロケット"}}}}'
          '</script>')
    (OUT / "index.html").write_text(
        page(f"{SITE_NAME}｜寝坊ロケットのブログ", DESCRIPTION, f"{BASE}/",
             intro + tag_cloud + '<h2 class="list-head">記事</h2>' + post_list(posts),
             extra=ld, hero="full"), encoding="utf-8")

    # タグページ
    for t, tagged in by_tag.items():
        (OUT / "tags" / f"{t}.html").write_text(page(
            f"#{t}の記事｜{SITE_NAME}", f"タグ「{t}」の記事一覧です。",
            f"{BASE}/tags/{quote(t)}.html",
            f'<nav class="breadcrumb"><a href="../">記事</a> &gt; #{html.escape(t)}</nav>'
            f'<h1 class="list-head">#{html.escape(t)}</h1>' + post_list(tagged, depth=1),
            depth=1), encoding="utf-8")

    # 記事ページ
    for i, p in enumerate(posts):
        newer = posts[i - 1] if i > 0 else None
        older = posts[i + 1] if i + 1 < len(posts) else None
        pager = '<nav class="pager" aria-label="前後の記事">'
        pager += (f'<a href="{older["slug"]}.html">&larr; {html.escape(older["title"])}</a>'
                  if older else "<span></span>")
        pager += (f'<a href="{newer["slug"]}.html">{html.escape(newer["title"])} &rarr;</a>'
                  if newer else "<span></span>")
        pager += "</nav>"
        related = [q for q in posts if q is not p and set(q["tags"]) & set(p["tags"])][:3]
        rel = ""
        if related:
            rel = ('<aside class="related"><h2>近いテーマの記事</h2><ul>' + "".join(
                f'<li><a href="{q["slug"]}.html">{html.escape(q["title"])}</a></li>'
                for q in related) + "</ul></aside>")
        ld = ('<script type="application/ld+json">'
              f'{{"@context":"https://schema.org","@type":"BlogPosting",'
              f'"headline":{json.dumps(p["title"], ensure_ascii=False)},'
              f'"datePublished":"{p["date"]}","inLanguage":"ja","url":"{p["url"]}",'
              f'"author":{{"@type":"Person","name":"寝坊ロケット"}},'
              f'"isPartOf":{{"@type":"Blog","name":"{SITE_NAME}","url":"{BASE}/"}}}}'
              '</script>')
        main = f"""<article>
<h1>{html.escape(p["title"])}</h1>
<p class="meta"><time datetime="{p["date"]}">{p["date"]}</time>｜読了時間 約{p["minutes"]}分 {tag_links(p["tags"], depth=1)}</p>
{md_to_html(p["body"])}
</article>
{rel}
{pager}"""
        (OUT / "posts" / f"{p['slug']}.html").write_text(
            page(f"{p['title']}｜{SITE_NAME}", p["description"], p["url"], main,
                 depth=1, og_type="article", extra=ld, narrow=True), encoding="utf-8")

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
        f"<article><h1>このブログについて</h1>\n{about_body}</article>", extra=ld, narrow=True),
        encoding="utf-8")

    # sitemap / robots / RSS
    today = date.today().isoformat()
    urls = [(f"{BASE}/", today), (f"{BASE}/about.html", today)] + \
           [(p["url"], p["date"]) for p in posts] + \
           [(f"{BASE}/tags/{quote(t)}.html", today) for t in by_tag]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        "".join(f"<url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) +
        "</urlset>\n", encoding="utf-8")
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
