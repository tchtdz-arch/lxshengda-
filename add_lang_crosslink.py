#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
为中英同名页面补正文互链 + 在中文 sitemap 页加收录结论（幂等）。

设计：
- 中文源页在 footer 前插入 .lang-xlink 区块，链向对应英文页；
  链接同时带 data-en / data-en-href，build_en.py 会把可见英文文案渲染出来、
  并把 href 改成回指中文页的相对路径，因此英文页无需手工维护。
- sitemap 页在 sec-head 后追加一段 .seo-status 收录结论（中文源，英文由
  build_en.py 依 data-en 渲染）。
- 样式追加在 assets/style.css 末尾。
- 全部幂等：检测标记不存在才插入，重复运行不会叠加。
"""
import io, os, re

HERE = os.path.dirname(os.path.abspath(__file__))

# 15 个中文源页（insights.html 由 build_zh_insights 生成，单独处理）
PAGES = [
    "index.html", "about.html", "products.html", "tech.html",
    "certification.html", "cases.html", "contact.html", "sitemap.html",
    "h13.html", "flywheel-rotor.html", "hot-work-dies.html",
    "oil-forgings.html", "cylinder-barrel.html", "stainless-forging.html",
    "forgings.html",
]

MARK = 'class="lang-xlink"'

# 英文显示文案（build_en.py 会渲染 data-en 为可见文本）；href 由 data-en-href 回指中文页
XLINK_TPL = '''<section class="lang-xlink"><div class="container">
<div class="xlink-note"><span data-en="Also available in Chinese" data-zh="本页另有英文版本">本页另有英文版本</span> · <a href="{page}">English version →</a></div>
</div></section>
'''

SEO_BLOCK = '''<section class="seo-status"><div class="container">
<div class="seo-card">
<h2 data-en="Search engine indexing" data-zh="搜索引擎收录说明">搜索引擎收录说明</h2>
<p data-en="All pages on this site have been verified as indexed by Bing through public search. Sitemaps and IndexNow submissions keep both language versions in sync with search engines. Matching Chinese and English pages carry reciprocal hreflang tags and in-content language links, telling search engines they are language versions of the same content — so neither version is mistaken for a duplicate and dropped." data-zh="全站页面均已通过公开搜索逐页核实，被 Bing 收录。网站地图与 IndexNow 推送让中英两个版本在搜索引擎中保持同步；中英同名页面之间设置了双向 hreflang 标注与正文互链，向搜索引擎标明二者是同一内容的语言版本，避免其中一版被误判为重复内容而丢弃。">全站页面均已通过公开搜索逐页核实，被 Bing 收录。网站地图与 IndexNow 推送让中英两个版本在搜索引擎中保持同步；中英同名页面之间设置了双向 hreflang 标注与正文互链，向搜索引擎标明二者是同一内容的语言版本，避免其中一版被误判为重复内容而丢弃。</p>
</div>
</div></section>
'''

CSS = '''
/* 中英同名页正文互链 + sitemap 收录结论 */
.lang-xlink{padding:0 24px 34px;background:#fff}
.lang-xlink .container{max-width:1180px;margin:0 auto}
.xlink-note{padding:13px 18px;background:#f7f8fb;border:1px solid #e8eaf0;border-radius:10px;font-size:13px;color:#5A6478}
.xlink-note a{color:#1B4F9C;text-decoration:none;font-weight:600}
.xlink-note a:hover{text-decoration:underline}
.seo-status{padding:0 24px 30px;background:#fff}
.seo-status .container{max-width:1180px;margin:0 auto}
.seo-card{padding:18px 20px;background:#fbfcff;border:1px solid #e4eaf5;border-radius:12px}
.seo-card h2{font-size:16px;margin:0 0 10px;color:#1B2233}
.seo-card p{font-size:13.5px;line-height:1.85;color:#5A6478;margin:0}
@media(max-width:760px){.lang-xlink,.seo-status{padding-left:18px;padding-right:18px}.xlink-note,.seo-card{padding:12px 14px;font-size:12.5px}}
'''


def add_xlink(page):
    p = os.path.join(HERE, page)
    if not os.path.exists(p):
        print("  skip(missing):", page)
        return 0
    s = io.open(p, encoding="utf-8").read()
    if MARK in s:
        print("  skip(exists):", page)
        return 0
    # 首页英文对应目录 en/，其余 en/<page>
    tgt = "en/" if page == "index.html" else "en/" + page
    block = XLINK_TPL.format(page=tgt)
    marker = '<footer class="site-footer">'
    if marker not in s:
        print("  skip(no footer):", page)
        return 0
    s = s.replace(marker, block + marker, 1)
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("  +xlink:", page, "->", tgt)
    return 1


def add_seo():
    p = os.path.join(HERE, "sitemap.html")
    s = io.open(p, encoding="utf-8").read()
    if 'class="seo-status"' in s:
        print("  skip(exists): sitemap seo block")
        return 0
    marker = '<div class="rel-grid">'
    if marker not in s:
        print("  skip(no rel-grid): sitemap")
        return 0
    s = s.replace(marker, SEO_BLOCK + marker, 1)
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("  +seo block: sitemap.html")
    return 1


def add_css():
    p = os.path.join(HERE, "assets", "style.css")
    s = io.open(p, encoding="utf-8").read()
    if ".lang-xlink" in s:
        print("  skip(exists): style.css")
        return 0
    io.open(p, "a", encoding="utf-8", newline="").write(CSS)
    print("  +css: style.css")
    return 1


def main():
    n = sum(add_xlink(p) for p in PAGES)
    n += add_seo()
    n += add_css()
    print(f"\n完成：{n} 处改动")


if __name__ == "__main__":
    main()
