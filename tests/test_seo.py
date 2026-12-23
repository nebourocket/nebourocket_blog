import json
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from seo import (absolute_url, head_metadata, home_graph, json_ld,
                 article_graph, sitemap_xml, about_graph)

BASE="https://nebourocket.is-a.dev/nebourocket_blog"

class HeadParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.meta={}; self.links={}
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=="meta":
            key=d.get("name") or d.get("property")
            if key:self.meta[key]=d.get("content")
        if tag=="link":self.links[d.get("rel")]=d.get("href")

class SeoTests(unittest.TestCase):
    def test_path(self):
        self.assertEqual(absolute_url(BASE),"https://nebourocket.is-a.dev/nebourocket_blog/")
        self.assertEqual(absolute_url(BASE,"posts/研究.html"), BASE+"/posts/%E7%A0%94%E7%A9%B6.html")
        with self.assertRaises(ValueError):absolute_url(BASE,"../other")
    def test_head(self):
        h=HeadParser(); h.feed(head_metadata('記事 "A"','比較 & 解説',BASE+'/posts/a.html','Blog',BASE))
        self.assertEqual(h.meta["description"],"比較 & 解説")
        self.assertEqual(h.meta["og:title"],'記事 "A"')
        self.assertEqual(h.meta["og:url"],h.links["canonical"])
        self.assertEqual(h.links["icon"],BASE+"/assets/favicon.svg")
        self.assertNotIn("og:image",h.meta)
    def test_real_image_only(self):
        h=HeadParser(); h.feed(head_metadata('記事','解説',BASE+"/", "Blog",BASE,image=BASE+"/photo.png",image_alt="画像"))
        self.assertEqual(h.meta["og:image"], BASE+"/photo.png")
        self.assertEqual(h.meta["twitter:card"],"summary_large_image")
    def test_json_script_escape(self):
        obj={"headline":"<script>x</script>&"}
        tag=json_ld(obj)
        self.assertEqual(tag.count("</script>"),1)
        self.assertEqual(json.loads(tag.split(">",1)[1].rsplit("</script>",1)[0]),obj)
    def test_site_graph(self):
        graph=home_graph(BASE,"Blog","desc")["@graph"]
        self.assertEqual([x["@type"] for x in graph],["WebSite","Blog"])
        self.assertEqual(graph[1]["author"]["url"],BASE+"/about.html")
    def test_article_unknown_facts_omitted(self):
        d=article_graph(BASE,"Blog",BASE+"/posts/a.html","題名","説明")
        for key in ("datePublished","dateModified","image"):self.assertNotIn(key,d)
        self.assertEqual(d["author"]["url"],BASE+"/about.html")
    def test_about(self):
        d=about_graph(BASE,"Blog");self.assertEqual(d["mainEntity"]["@type"],"Person")
    def test_sitemap_valid_omits_unknown_dates(self):
        xml=sitemap_xml([(BASE+"/",None),(BASE+"/posts/a.html","2026-12-23")])
        root=ET.fromstring(xml); ns={"s":"http://www.sitemaps.org/schemas/sitemap/0.9"}
        self.assertEqual(len(root.findall("s:url",ns)),2)
        self.assertEqual(len(root.findall(".//s:lastmod",ns)),1)
        with self.assertRaises(ValueError):sitemap_xml([(BASE+"/",None),(BASE+"/",None)])

if __name__=="__main__":unittest.main()
