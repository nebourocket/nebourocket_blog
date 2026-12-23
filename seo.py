"""Deterministic, offline SEO helpers for the static blog.

No requests, ranking claims, or synthetic dates. Callers supply published facts.
"""
from datetime import date
from html import escape
from urllib.parse import urlsplit, quote
import json


def absolute_url(base, path=""):
    """Canonical paths from known unencoded segments, never a second domain."""
    if not path:
        return base.rstrip("/") + "/"
    if path.startswith("/") or "\\" in path or any(x in {".", ".."} for x in path.split("/")):
        raise ValueError("Expected a site-relative path")
    return base.rstrip("/") + "/" + "/".join(quote(x, safe="") for x in path.split("/"))


def json_ld(obj):
    """JSON safe in an HTML script element, including article text with </script>."""
    payload = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return '<script type="application/ld+json">' + payload + "</script>"


def _https_url(url):
    v = urlsplit(url)
    if v.scheme != "https" or not v.hostname or v.username or v.password:
        raise ValueError("Expected an HTTPS URL without credentials")
    return url


def head_metadata(title, desc, url, site_name, base, *, og_type="website",
                  locale="ja_JP", favicon="assets/favicon.svg",
                  image=None, image_alt=None, published=None, modified=None):
    """Common static head tags. Supply an actual image URL only if published."""
    canonical = escape(_https_url(url), quote=True)
    title = escape(title, quote=True)
    desc = escape(desc, quote=True)
    site_name = escape(site_name, quote=True)
    favicon = escape(absolute_url(base, favicon), quote=True)
    feed = escape(absolute_url(base, "feed.xml"), quote=True)
    image_tags = ""
    card = "summary"
    if image:
        card = "summary_large_image"
        image = escape(_https_url(image), quote=True)
        image_tags = (f'<meta property="og:image" content="{image}">\n'
                      f'<meta name="twitter:image" content="{image}">\n')
        if image_alt:
            alt = escape(image_alt, quote=True)
            image_tags += (f'<meta property="og:image:alt" content="{alt}">\n'
                           f'<meta name="twitter:image:alt" content="{alt}">\n')
    dates = ""
    if og_type == "article":
        if published:
            dates += f'<meta property="article:published_time" content="{escape(published, quote=True)}">\n'
        if modified:
            dates += f'<meta property="article:modified_time" content="{escape(modified, quote=True)}">\n'
    return f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canonical}">
<link rel="icon" type="image/svg+xml" sizes="any" href="{favicon}">
<meta property="og:type" content="{escape(og_type, quote=True)}">
<meta property="og:site_name" content="{site_name}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canonical}">
<meta property="og:locale" content="{escape(locale, quote=True)}">
{image_tags}{dates}<meta name="twitter:card" content="{card}">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<link rel="alternate" type="application/rss+xml" title="{site_name} RSS" href="{feed}">"""


def author(base, name="寝坊ロケット"):
    return {"@type": "Person", "@id": absolute_url(base, "about.html") + "#author",
            "name": name, "url": absolute_url(base, "about.html")}


def home_graph(base, site_name, description, *, language="ja"):
    url = absolute_url(base)
    who = author(base)
    return {"@context": "https://schema.org", "@graph": [
        {"@type": "WebSite", "@id": url+"#website", "url": url, "name": site_name,
         "description": description, "inLanguage": language, "publisher": who},
        {"@type": "Blog", "@id": url+"#blog", "url": url, "name": site_name,
         "description": description, "inLanguage": language, "author": who,
         "isPartOf": {"@id": url+"#website"}},
    ]}


def article_graph(base, site_name, url, headline, description, *,
                  published=None, modified=None, language="ja", image=None):
    obj = {"@context": "https://schema.org", "@type": "BlogPosting",
           "@id": url+"#article", "mainEntityOfPage": {"@type": "WebPage", "@id": url},
           "url": url, "headline": headline, "description": description,
           "inLanguage": language, "author": author(base), "publisher": author(base),
           "isPartOf": {"@type": "Blog", "@id": absolute_url(base)+"#blog",
                        "name": site_name, "url": absolute_url(base)}}
    if published:
        obj["datePublished"] = published
    if modified:
        obj["dateModified"] = modified
    if image:
        obj["image"] = [_https_url(image)]
    return obj


def about_graph(base, site_name, *, language="ja"):
    url = absolute_url(base, "about.html")
    return {"@context": "https://schema.org", "@type": "ProfilePage",
            "@id": url+"#page", "url": url, "name": "このブログについて",
            "inLanguage": language, "mainEntity": author(base),
            "isPartOf": {"@type": "WebSite", "@id": absolute_url(base)+"#website",
                         "name": site_name, "url": absolute_url(base)}}


def sitemap_xml(entries):
    """List (canonical_url, true last significant update YYYY-MM-DD or None)."""
    seen = set()
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, lastmod in entries:
        _https_url(url)
        if url in seen:
            raise ValueError("Duplicate canonical sitemap URL")
        seen.add(url)
        item = f"<url><loc>{escape(url)}</loc>"
        if lastmod:
            if not isinstance(lastmod,str) or date.fromisoformat(lastmod).isoformat() != lastmod:
                raise ValueError("Expected actual YYYY-MM-DD lastmod")
            item += f"<lastmod>{lastmod}</lastmod>"
        lines.append(item+"</url>")
    return "\n".join(lines+["</urlset>", ""])
