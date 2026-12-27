#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 3 组采购决策型落地页（中英共 6 页），并补齐站内入口、sitemap 与 llms.txt。

运行：python build_landing_pages.py
只写本地文件，不执行 git 提交或推送。
"""
from pathlib import Path
from urllib.parse import quote
import html
import json
import re

HERE = Path(__file__).resolve().parent
SITE = "https://www.lxshengda.com"
TODAY = "2026-12-19"
EMAIL = "sales@lxshengda.com"

LANDING_PAGES = {
    "zh": [
        ("h13-die-steel-supplier.html", "H13 模具钢供应商｜宝钢渠道 · 圆钢 · 锻件 · 热处理 | 郎溪胜达"),
        ("flywheel-rotor-forging-manufacturer.html", "飞轮储能转子锻件厂家｜10⁷ 周次疲劳验证 · 全流程 UT | 郎溪胜达"),
        ("25cr2ni4mov-forgings.html", "25Cr2Ni4MoV 锻件厂家｜转子 · 轴类 · 饼环锻件定制 | 郎溪胜达"),
    ],
    "en": [
        ("h13-die-steel-supplier.html", "H13 Die Steel Supplier | Genuine Baosteel Channel | Shengda"),
        ("flywheel-rotor-forging-manufacturer.html", "Flywheel Rotor Forging Manufacturer | Energy Storage | Shengda"),
        ("25cr2ni4mov-forgings.html", "25Cr2Ni4MoV Forgings | Rotor, Shaft & Ring Supplier | Shengda"),
    ],
}

# 落地页 → 询价来源代码。contact.html 收到 ?src=... 后会预选对应产品，
# 并把来源采购页写进询价邮件，方便在拿到统计 ID 之前也能做人工归因。
SOURCE_BY_SLUG = {
    "h13-die-steel-supplier.html": "h13",
    "flywheel-rotor-forging-manufacturer.html": "flywheel",
    "25cr2ni4mov-forgings.html": "25cr",
}

# 可打印询价清单 PDF（中英各 3 份，位于 /downloads/），从采购页侧栏直接下载。
CHECKLIST_BY_SLUG = {
    "h13-die-steel-supplier.html": "h13-rfq-checklist",
    "flywheel-rotor-forging-manufacturer.html": "flywheel-rfq-checklist",
    "25cr2ni4mov-forgings.html": "25cr-rfq-checklist",
}

MAIL_TOPIC_BY_SLUG = {
    "h13-die-steel-supplier.html": ("H13 die steel", "H13 模具钢"),
    "flywheel-rotor-forging-manufacturer.html": ("Flywheel rotor forgings", "飞轮储能转子锻件"),
    "25cr2ni4mov-forgings.html": ("25Cr2Ni4MoV forgings", "25Cr2Ni4MoV 锻件"),
}

SOCIAL_HTML = (
    '<div class="f-line f-social">'
    '<a href="https://www.facebook.com/profile.php?id=61596347517612" target="_blank" rel="noopener" aria-label="Facebook" title="Facebook">'
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22 12.06C22 6.5 17.52 2 12 2S2 6.5 2 12.06c0 5.02 3.66 9.18 8.44 9.94v-7.03H7.9v-2.91h2.54V9.85c0-2.5 1.49-3.89 3.77-3.89 1.09 0 2.24.2 2.24.2v2.46h-1.26c-1.24 0-1.63.77-1.63 1.56v1.88h2.78l-.45 2.91h-2.33V22c4.78-.76 8.44-4.92 8.44-9.94z"/></svg></a>'
    '<a href="https://www.linkedin.com/in/%E6%96%8C-%E5%90%B4-307315445/" target="_blank" rel="noopener" aria-label="LinkedIn" title="LinkedIn">'
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.45 20.45h-3.56v-5.57c0-1.33-.02-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.34V9h3.42v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.07 2.07 0 1 1 0-4.14 2.07 2.07 0 0 1 0 4.14zM7.12 20.45H3.55V9h3.57v11.45z"/></svg></a>'
    '</div>'
)


def header_html(lang, slug):
    if lang == "zh":
        links = (
            '<a data-en="Home" data-zh="首页" href="./">首页</a>\n'
            '<a data-en="About" data-zh="关于我们" href="about.html">关于我们</a>\n'
            '<a data-en="Products" data-zh="产品介绍" href="products.html">产品介绍</a>\n'
            '<a data-en="Technology" data-zh="技术实力" href="tech.html">技术实力</a>\n'
            '<a data-en="Certification" data-zh="资质认证" href="certification.html">资质认证</a>\n'
            '<a data-en="Cases" data-zh="客户案例" href="cases.html">客户案例</a>\n'
            '<a data-en="Contact" data-zh="联系我们" href="contact.html">联系我们</a>\n'
            '<a class="nav-cta" data-en="Get a Quote" data-zh="获取报价" href="contact.html#inquiryForm">获取报价</a>\n'
            f'<a aria-label="Switch to English" class="lang-switch" id="langToggle" href="en/{slug}">EN</a>'
        )
        logo = '<a class="logo" href="./">\n<img alt="郎溪胜达锻造" decoding="async" src="logo.webp"/>\n</a>'
        toggle = "☰"
    else:
        links = (
            '<a data-en="Home" data-zh="首页" href="./">Home</a>\n'
            '<a data-en="About" data-zh="关于我们" href="about.html">About</a>\n'
            '<a data-en="Products" data-zh="产品介绍" href="products.html">Products</a>\n'
            '<a data-en="Technology" data-zh="技术实力" href="tech.html">Technology</a>\n'
            '<a data-en="Certification" data-zh="资质认证" href="certification.html">Certification</a>\n'
            '<a data-en="Cases" data-zh="客户案例" href="cases.html">Cases</a>\n'
            '<a data-en="Contact" data-zh="联系我们" href="contact.html">Contact</a>\n'
            '<a class="nav-cta" data-en="Get a Quote" data-zh="获取报价" href="contact.html#inquiryForm">Get a Quote</a>\n'
            f'<a aria-label="Switch to Chinese" class="lang-switch" id="langToggle" href="../{slug}">中文</a>'
        )
        logo = '<a class="logo" href="./">\n<img alt="Langxi Shengda Forging" decoding="async" src="../logo.webp"/>\n</a>'
        toggle = "☰"
    return (
        '<header class="site-header">\n<div class="nav-wrap">\n'
        f'{logo}\n<button aria-label="菜单" class="nav-toggle" id="navToggle">{toggle}</button>\n'
        f'<nav class="main-nav" id="mainNav">\n{links}\n</nav>\n</div>\n</header>'
    )


def footer_html(lang, slug):
    if lang == "zh":
        return (
            '<footer class="site-footer">\n'
            '<div class="f-line">© <span id="year"></span> 郎溪胜达锻造有限公司 · 安徽省宣城市郎溪县经济开发区索埂路 10 号</div>\n'
            '<div class="f-line">模具钢 H13 · 热作模具锻件 · 各类锻件 · 飞轮储能转子锻件 · 油缸筒体 · 石油锻件 · 锻造/热处理/精密加工一体化服务</div>\n'
            '<div class="f-line"><a href="tel:17756343718">177 5634 3718</a> (微信同号) · <a href="tel:18930646778">189 3064 6778</a> (微信同号) · <a href="mailto:sales@lxshengda.com">sales@lxshengda.com</a></div>\n'
            f'{SOCIAL_HTML}\n'
            '<div class="f-line"><a href="sitemap.html">网站地图</a></div>\n'
            f'<div class="f-line"><a href="en/{slug}">English Version</a></div>\n'
            '<div class="f-line f-beian"><a href="https://beian.miit.gov.cn/" rel="noopener nofollow" target="_blank">沪ICP备2026054259号</a></div>\n'
            '</footer>'
        )
    return (
        '<footer class="site-footer">\n'
        '<div class="f-line">© <span id="year"></span> Langxi Shengda Forging Co., Ltd. · No. 10 Suogeng Road, Langxi Economic Development Zone, Xuancheng, Anhui, China</div>\n'
        '<div class="f-line">H13 Die Steel · Hot-Work Die Forgings · Various Forgings · Flywheel Rotor Forgings · Hydraulic Cylinder Barrels · Oil &amp; Gas Forgings · Integrated Forging / Heat Treatment / Precision Machining</div>\n'
        '<div class="f-line"><a href="tel:+8617756343718">+86 177 5634 3718</a> (WeChat) · <a href="tel:+8618930646778">+86 189 3064 6778</a> (WeChat) · <a href="mailto:sales@lxshengda.com">sales@lxshengda.com</a></div>\n'
        f'{SOCIAL_HTML}\n'
        '<div class="f-line"><a href="sitemap.html">Sitemap</a></div>\n'
        f'<div class="f-line"><a href="../{slug}">中文版</a></div>\n'
        '<div class="f-line f-beian"><a href="https://beian.miit.gov.cn/" rel="noopener nofollow" target="_blank">沪ICP备2026054259号</a></div>\n'
        '</footer>'
    )


def tail_html(lang):
    prefix = "" if lang == "zh" else "../"
    forced = "zh" if lang == "zh" else "en"
    return f'''<script>window.LX_FORCE_LANG='{forced}';</script><script src="{prefix}assets/main.js?v=e14bb4a8"></script>
<!-- 360 自动收录（占位，与全站其它页面保持一致）-->
<script>
(function () {{
    var s3 = document.createElement('script');
    s3.id = 'sozz';
    if (window.location.protocol === 'https:') {{
        s3.src = 'https://jspassport.ssl.qhimg.com/11.0.1.js?SITE_TOKEN';
    }} else {{
        s3.src = 'http://js.passport.qihucdn.com/11.0.1.js?SITE_TOKEN';
    }}
    s3.async = true;
    (document.body || document.head || document.documentElement).appendChild(s3);
}})();
</script>
<!-- 百度自动推送 -->
<script>
(function(){{
    var bp = document.createElement('script');
    var curProtocol = window.location.protocol.split(':')[0];
    if (curProtocol === 'https') {{
        bp.src = 'https://zz.bdstatic.com/linksubmit/push.js';
    }} else {{
        bp.src = 'http://push.zhanzhang.baidu.com/push.js';
    }}
    var s = document.getElementsByTagName("script")[0];
    s.parentNode.insertBefore(bp, s);
}})();
</script>
<!-- 图片灯箱 -->
<div class="lightbox" id="certLightbox" onclick="closeLightbox(event)">
<button aria-label="关闭" class="lb-close">×</button>
<img alt="大图" decoding="async" id="lightboxImg" loading="lazy"/>
<div class="lb-cap" id="lightboxCap"></div>
</div>'''


def lead_section(eyebrow, h2, lead=None):
    p = f"\n<p>{lead}</p>" if lead else ""
    return f'<div class="sec-head">\n<div class="en">{eyebrow}</div>\n<h2>{h2}</h2>{p}\n</div>'


def adv_grid(items):
    parts = []
    for i, (title, body) in enumerate(items, 1):
        parts.append(
            f'<div class="adv-item">\n<div class="adv-num">{i:02d}</div>\n'
            f'<h3>{title}</h3>\n<p>{body}</p>\n</div>'
        )
    return '<div class="adv-grid">\n' + "\n".join(parts) + "\n</div>"


def app_grid(items):
    parts = []
    for icon, title, body in items:
        parts.append(
            f'<div class="app-card"><div class="ic">{icon}</div>'
            f'<h3>{title}</h3><p>{body}</p></div>'
        )
    return '<div class="app-grid">\n' + "\n".join(parts) + "\n</div>"


def data_table(headers, rows):
    th = "".join(f"<th>{h}</th>" for h in headers)
    trs = []
    for row in rows:
        cells = []
        for j, cell in enumerate(row):
            cls = ' class="g-gb"' if j == 0 else ""
            cells.append(f"<td{cls}>{cell}</td>")
        trs.append("<tr>" + "".join(cells) + "</tr>")
    return (
        '<div class="grade-wrap">\n<table class="grade-table">\n<thead>\n'
        f'<tr>{th}</tr>\n</thead>\n<tbody>\n'
        + "\n".join(trs)
        + "\n</tbody>\n</table>\n</div>"
    )


def route_html(items):
    parts = []
    for i, (title, body) in enumerate(items, 1):
        parts.append(
            f'<div class="route-item">\n<div class="route-dot">{i}</div>\n'
            f'<div class="route-body"><b>{title}</b><span>{body}</span></div>\n</div>'
        )
    return '<div class="route">\n' + "\n".join(parts) + "\n</div>"


def faq_html(faqs):
    parts = []
    for q, a in faqs:
        parts.append(
            f'<details class="faq-item">\n<summary>{q}</summary>\n'
            f'<div class="a-body"><p>{a}</p></div>\n</details>'
        )
    return '<div class="faq-list">\n' + "\n".join(parts) + "\n</div>"


def related_html(items):
    parts = []
    for href, icon, title, body, more in items:
        parts.append(
            f'<a class="portal-card" href="{href}">\n<div class="pc-ic">{icon}</div>\n'
            f'<h3>{title}</h3>\n<p>{body}</p>\n<span class="pc-more">{more}</span>\n</a>'
        )
    return '<div class="rel-grid">\n' + "\n".join(parts) + "\n</div>"


def cta_section(eyebrow, h2, lead, primary_label, secondary_label, subject, phone_html):
    mail = "mailto:" + EMAIL + "?subject=" + quote(subject)
    return (
        '<section class="contact-band lp-cta-band" id="quote">\n<div class="container">\n'
        + lead_section(eyebrow, h2, lead)
        + '\n<div class="lp-cta-actions">\n'
        + f'<a class="btn btn-primary" href="contact.html#inquiryForm">{primary_label}</a>\n'
        + f'<a class="btn btn-ghost" href="{mail}">{secondary_label}</a>\n</div>\n'
        + f'<p class="lp-cta-contact">{phone_html}</p>\n'
        + '</div>\n</section>'
    )


def hero_html(lang, slug, *, tag, h1, lead, chips, buttons, crumb, crumb_label, rfq_kicker, rfq_title, rfq_items, rfq_subject, rfq_note):
    prefix = "" if lang == "zh" else "../"
    mail = "mailto:" + EMAIL + "?subject=" + quote(rfq_subject)
    crumb_parts = []
    for text, href in crumb:
        crumb_parts.append(f'<a href="{href}">{text}</a>')
    crumbs = '<span class="sep">›</span>'.join(crumb_parts)
    chip_html = "\n".join(f'<div class="chip">{c}</div>' for c in chips)
    btn_html = "\n".join(buttons)
    rfq_lis = "\n".join(f'<li>{x}</li>' for x in rfq_items)
    checklist_label = "下载可打印的询价清单（PDF）↓" if lang == "zh" else "Download the printable RFQ checklist (PDF) ↓"
    checklist_html = (
        f'<a class="rfq-checklist" href="{prefix}downloads/{CHECKLIST_BY_SLUG[slug]}-{lang}.pdf" '
        f'download data-cta="rfq_checklist_download">{checklist_label}</a>'
    )
    return f'''<section class="hero lp-hero">
<div class="hero-inner">
<div class="hero-copy">
<nav class="lp-crumb" aria-label="Breadcrumb">{crumbs}<span class="sep">›</span><span>{crumb_label}</span></nav>
<span class="hero-tag">{tag}</span>
<h1>{h1}</h1>
<p class="lead">{lead}</p>
<div class="hero-meta">
{chip_html}
</div>
<div class="hero-btns">
{btn_html}
</div>
</div>
<aside class="lp-rfq" aria-label="RFQ checklist">
<div class="rfq-kicker">{rfq_kicker}</div>
<h2>{rfq_title}</h2>
<ul>
{rfq_lis}
</ul>
<a class="rfq-mail" href="{mail}">{EMAIL} →</a>
<p class="rfq-note">{rfq_note}</p>
{checklist_html}
<hr class="lp-rfq-sep"/>
<a class="lp-rfq-contact" href="contact.html#inquiryForm">{ "在线询价 / 发送图纸 →" if lang == "zh" else "Send your drawing via the inquiry form →" }</a>
</aside>
</div>
</section>'''


def render_document(*, lang, slug, title, desc, keywords, og_image, main_html, faqs, product_ld, breadcrumb):
    canonical = (SITE + ("/" if lang == "zh" else "/en/") + slug)
    # Product/schema identity: include the canonical page URL on all six versions.
    product_ld = {**product_ld, "url": canonical}
    zh_url = SITE + "/" + slug
    en_url = SITE + "/en/" + slug
    escaped_title = html.escape(title)
    escaped_desc = html.escape(desc, quote=True)
    escaped_keywords = html.escape(keywords, quote=True)
    lang_attr = "zh-CN" if lang == "zh" else "en"
    locale = "zh_CN" if lang == "zh" else "en_US"
    alt_locale = "en_US" if lang == "zh" else "zh_CN"
    prefix = "" if lang == "zh" else "../"
    og_type = "website"

    breadcrumb_items = []
    for i, (name, url) in enumerate(breadcrumb, 1):
        breadcrumb_items.append({
            "@type": "ListItem",
            "position": i,
            "name": name,
            "item": url,
        })
    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": breadcrumb_items,
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in faqs
        ],
    }
    ld_blocks = "\n".join(
        '<script type="application/ld+json">\n' + json.dumps(obj, ensure_ascii=False, indent=2) + "\n</script>"
        for obj in (product_ld, breadcrumb_ld, faq_ld)
    )
    if lang == "zh":
        xlink_text = '本页另有英文版本 · <a href="en/' + slug + '">English version →</a>'
    else:
        xlink_text = 'Also available in Chinese · <a href="../' + slug + '">中文版</a>'
    prefix = "" if lang == "zh" else "../"
    if lang == "zh":
        mobile_cta = f'''<div class="lp-mobile-cta" aria-label="快速询价与资料">
<a class="btn btn-primary" href="contact.html#inquiryForm">获取报价 →</a>
<a class="btn btn-ghost" href="{prefix}downloads/{CHECKLIST_BY_SLUG[slug]}-zh.pdf" download data-cta="rfq_checklist_download">询价清单 ↓</a>
</div>'''
    else:
        mobile_cta = f'''<div class="lp-mobile-cta" aria-label="Quick inquiry and checklist">
<a class="btn btn-primary" href="contact.html#inquiryForm">Request a quote →</a>
<a class="btn btn-ghost" href="{prefix}downloads/{CHECKLIST_BY_SLUG[slug]}-en.pdf" download data-cta="rfq_checklist_download">RFQ checklist ↓</a>
</div>'''

    return f'''<!DOCTYPE html>
<html lang="{lang_attr}">
<head>
<meta charset="utf-8"/>
<link href="{prefix}favicon.png" rel="icon" type="image/png"/>
<meta content="width=device-width, initial-scale=1.0" name="viewport"/>
<title>{escaped_title}</title>
<meta content="{escaped_desc}" name="description"/>
<meta content="{escaped_keywords}" name="keywords"/>
<meta content="index, follow" name="robots"/>
<meta content="郎溪胜达锻造有限公司" name="author"/>
<link href="{canonical}" rel="canonical"/>
<meta content="pc,mobile" name="applicable-device"/>
<meta content="webkit" name="renderer"/>
<meta content="IE=edge" http-equiv="X-UA-Compatible"/>
<meta content="telephone=no" name="format-detection"/>
<link href="{prefix}assets/style.css?v=ec855b42" rel="stylesheet"/>
<link href="{prefix}assets/landing.css?v=20261219" rel="stylesheet"/>
<!-- Open Graph -->
<meta content="{og_type}" property="og:type"/>
<meta content="Langxi Shengda Forging Co., Ltd." property="og:site_name"/>
<meta content="{escaped_title}" property="og:title"/>
<meta content="{escaped_desc}" property="og:description"/>
<meta content="{canonical}" property="og:url"/>
<meta content="{SITE}{og_image}" property="og:image"/>
<meta content="{locale}" property="og:locale"/>
<meta content="{alt_locale}" property="og:locale:alternate"/>
<!-- Twitter Card -->
<meta content="summary_large_image" name="twitter:card"/>
<meta content="{escaped_title}" name="twitter:title"/>
<meta content="{escaped_desc}" name="twitter:description"/>
<meta content="{SITE}{og_image}" name="twitter:image"/>
<!-- 百度 / 360 站长平台验证 -->
<meta content="codeva-cIOc4y6zQh" name="baidu-site-verification"/>
<meta content="0366c5fcc7cb1f90a9a221840b34f24e" name="360-site-verification"/>
<!-- 结构化数据 JSON-LD -->
{ld_blocks}
<link href="{zh_url}" hreflang="zh-CN" rel="alternate"/>
<link href="{en_url}" hreflang="en" rel="alternate"/>
<link href="{zh_url}" hreflang="x-default" rel="alternate"/>
<script async src="/tracking.js"></script>
</head>
<body>
{header_html(lang, slug)}
<main id="main">
{main_html}
</main>
<section class="lang-xlink"><div class="container">
<div class="xlink-note">{xlink_text}</div>
</div></section>
{footer_html(lang, slug)}
{mobile_cta}
{tail_html(lang)}
</body>
</html>
'''


# =====================================================================
# H13 die steel supplier — 中文
# =====================================================================
def h13_zh():
    slug = "h13-die-steel-supplier.html"
    faqs = [
        (
            "你们供应的是正品宝钢 H13 吗？",
            "是。我们依托关联公司上海禹鸿模具材料有限公司的宝武特钢工模具钢授权经销资质，供应正品宝钢 H13 圆钢、锻件及热处理态产品，并可提供相应质保文件。",
        ),
        (
            "SKD61、1.2344 或 4Cr5MoSiV1 的订单可以对接吗？",
            "可以。H13 对应美标 AISI，4Cr5MoSiV1 对应国标 GB/T 1299，SKD61 对应日标 JIS，1.2344 对应德标 DIN。报价和验收请以图纸标注的标准、牌号与技术要求为准。",
        ),
        (
            "可以按图纸定制模块或热处理件吗？",
            "可以。我们提供退火态圆钢、锻件毛坯/粗加工件及热处理态产品，可按图纸进行切割、锻造或机加工；具体尺寸、公差与交货状态在订单前确认。",
        ),
        (
            "H13 出厂前做哪些检验？",
            "可按 NADCA #207、SEP 1614、VDG ASA 进行金相检验，覆盖非金属夹杂物、晶粒度与退火组织；按 GB/T 228.1-2021 进行拉伸试验，并配套 UT 超声波探伤，检验报告随货交付。",
        ),
        (
            "怎样更快拿到 H13 的报价？",
            "请发送图纸或尺寸、牌号与标准、供货状态、数量和验收要求（如 UT 标准与等级、金相或力学项目）；说明交货地和期望交期，有助于我们给出完整供货方案。",
        ),
        (
            "H13模具钢锻件厂家怎么选？",
            "H13 是常用的热作模具钢。选厂家时先看渠道能否追溯，再看检测和交付能力。胜达通过关联公司上海禹鸿模具材料有限公司的宝武特冶授权渠道供应宝钢 H13；可按 NADCA #207、SEP 1614、VDG ASA 做金相检验，按 GB/T 228.1-2021 做拉伸试验，并配套 UT 探伤报告。采购时建议核对质保书与订单批号是否一致，明确退火圆钢、锻件毛坯/模块或热处理态的供货形态，以及后续切割、锻造、机加工范围。",
        ),
        (
            "宝武特冶授权是胜达自己的吗？",
            "不是。宝武特冶圆棒协议用户授权（编号 BT2627-140YX，有效期至 2027 年 2 月 28 日）由关联公司上海禹鸿模具材料有限公司持有，郎溪胜达不是授权持有人。我们通过该授权渠道供应正品宝钢 H13，可提供相应质保文件。",
        ),
        (
            "胜达锻造的 H13 模具钢在哪里生产？",
            "H13 模具钢的生产基地位于安徽省宣城市郎溪经济开发区索埂路10号，占地约20,000平方米；锻造、热处理、UT检测与精密加工在同一生产体系内完成。宝钢 H13 通过关联公司上海禹鸿模具材料有限公司的宝武特冶授权渠道供应。",
        ),
    ]
    breadcrumb = [
        ("首页", SITE + "/"),
        ("产品介绍", SITE + "/products.html"),
        ("H13 模具钢供应商", SITE + "/" + slug),
    ]
    product_ld = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": "H13 模具钢供应 — 圆钢、锻件与热处理态产品",
        "alternateName": "H13 / 4Cr5MoSiV1 / SKD61 / 1.2344 热作模具钢",
        "image": [
            SITE + "/h13-stock-bars.webp",
            SITE + "/products-collage.webp",
            SITE + "/cert-baowu-shouquan.webp",
        ],
        "description": "正品宝钢 H13 模具钢供应：退火态圆钢、锻件毛坯/模块及热处理态产品，配套金相检验、拉伸试验与 UT 超声波探伤报告。",
        "brand": {"@type": "Brand", "name": "Langxi Shengda Forging / 上海禹鸿模具材料"},
        "manufacturer": {
            "@type": "Organization",
            "name": "郎溪胜达锻造有限公司",
            "url": SITE + "/",
        },
        "material": "H13 热作模具钢（4Cr5MoSiV1 / SKD61 / 1.2344）",
        "category": "模具钢供应商 / 热作模具钢",
    }
    hero = hero_html(
        "zh", slug,
        tag="宝钢正品渠道 · 锻造 / 热处理 / 精密加工一体化",
        h1='H13 模具钢锻件厂家与供应商<br><span class="hl">圆钢 · 锻件 · 热处理一体化</span>',
        lead="正在找稳定的 H13 模具钢锻件厂家或供应商？宝武特冶圆棒协议用户授权（编号 BT2627-140YX）由关联公司上海禹鸿模具材料有限公司持有，郎溪胜达通过该授权渠道供应正品宝钢 H13：退火态圆钢、锻件毛坯与模块、热处理态产品，配套金相、力学与 UT 探伤报告。",
        chips=[
            "<b>H13</b> · 4Cr5MoSiV1 · SKD61 · 1.2344",
            "<b>金相检验</b> NADCA #207 / SEP 1614 / VDG ASA",
            "<b>拉伸试验</b> GB/T 228.1-2021",
            "<b>ISO 9001 / 14001 / 45001</b>",
        ],
        buttons=[
            '<a class="btn btn-primary" href="contact.html#inquiryForm">获取 H13 报价 →</a>',
            '<a class="btn btn-ghost" href="h13.html">查看 H13 产品详情</a>',
        ],
        crumb=[("首页", "./"), ("产品介绍", "products.html")],
        crumb_label="H13 模具钢供应商",
        rfq_kicker="RFQ Checklist",
        rfq_title="询价前准备这 4 项，报价更快",
        rfq_items=[
            "牌号与用途：H13、SKD61、1.2344 或按图纸；压铸、热锻、挤压等工况",
            "规格与数量：圆钢直径、模块尺寸、单重或件数",
            "供货状态：退火态圆钢、锻件毛坯 / 模块或热处理态",
            "验收要求：UT 标准与等级、金相、力学性能等项目",
        ],
        rfq_subject="H13 模具钢报价",
        rfq_note="欢迎直接发送图纸、尺寸清单或技术条件。",
    )

    why = (
        '<section class="lp-alt" id="why-shengda">\n<div class="container">\n'
        + lead_section(
            "WHY SHENGDA",
            "选 H13 供应商，先看这四件事",
            "材料来源、金相检验、力学数据和加工配套，一个供应商全部说清楚。",
        )
        + "\n"
        + adv_grid([
            (
                "宝钢正品渠道",
                "依托关联公司上海禹鸿模具材料有限公司的宝武特钢工模具钢授权经销资质，供应正品宝钢 H13，来源可查、质保文件齐全。",
            ),
            (
                "金相检验把关",
                "按 NADCA #207、SEP 1614、VDG ASA 检验非金属夹杂物、晶粒度与退火组织，微观质量有据可查。",
            ),
            (
                "力学数据可证",
                "按 GB/T 228.1-2021 完成拉伸试验，以检测数据确认材料状态，而不是只凭经验。",
            ),
            (
                "一体化配套",
                "圆钢切割、锻造、热处理、机加工与 UT 探伤在同一链条完成，减少外协与转序损耗。",
            ),
        ])
        + '\n<p class="lp-center-note">安徽郎溪 20,000 ㎡ 生产基地 · 锻造 / 热处理 / 精密加工一体化 · ISO 9001 / 14001 / 45001</p>\n'
        + "</div>\n</section>"
    )

    applications = (
        '<section class="prod-band" id="applications">\n<div class="container">\n'
        + lead_section(
            "H13 APPLICATIONS",
            "从压铸模到热锻模，按工况选 H13",
            "H13 是铬钼钒系热作模具钢，广泛用于高温、高负荷的热作模具场景。",
        )
        + "\n"
        + app_grid([
            ("🧊", "压铸模具", "铝、镁、锌合金压铸模的型腔与型芯，要求红硬性与抗热疲劳性能。"),
            ("🔨", "热锻模具", "各类热锻模、挤压模与热冲模，承受反复热冲击与机械载荷。"),
            ("⚙️", "精密模具", "对尺寸稳定性与表面质量要求高的精密成型模具与工装。"),
        ])
        + "\n</div>\n</section>"
    )

    glance = (
        '<section class="lp-alt" id="h13-at-a-glance">\n<div class="container">\n'
        + lead_section(
            "H13 AT A GLANCE",
            "H13 模具钢供货速览",
            "按图纸和验收条款组织供货，规格、状态与检验项目逐项确认。",
        )
        + "\n"
        + data_table(
            ["采购关注点", "胜达的供货范围"],
            [
                ["对应牌号", "H13（AISI）· 4Cr5MoSiV1（GB/T 1299）· SKD61（JIS）· 1.2344 / X40CrMoV5-1（DIN）"],
                ["供货形态", "退火态圆钢 · 锻件毛坯 / 模具模块 · 粗加工件 · 热处理态产品"],
                ["典型用途", "压铸模具 · 热锻模具 · 挤压模具 · 热冲压模具 · 精密模具"],
                ["金相检验", "NADCA #207 / SEP 1614 / VDG ASA：非金属夹杂物、晶粒度、退火组织"],
                ["力学性能", "GB/T 228.1-2021 拉伸试验"],
                ["随货文件", "质保文件、检验报告、UT 探伤报告与力学性能数据"],
            ],
        )
        + '\n<p class="grade-note">※ 牌号对照仅供选材参考，最终以合同约定标准、化学成分及质保书为准。</p>\n'
        + '<p class="lp-center-note"><a href="h13.html">查看 H13 产品详情与完整检验说明 →</a>　·　<a href="insights/h13-1-2344-skd61-difference.html">阅读牌号对照技术文章 →</a></p>\n'
        + '<div class="product-gallery lp-gallery">\n'
        + '<div class="pg-item"><img alt="宝武特冶授权证明 · 上海禹鸿模具材料有限公司为宝武特种冶金有限公司圆棒协议用户" class="zoomable" data-zh-cap="宝武特冶授权证明 · 关联公司上海禹鸿模具材料有限公司为宝武特种冶金有限公司圆棒协议用户" loading="lazy" onclick="openLightbox(\'cert-baowu-shouquan.webp\',this)" src="cert-baowu-shouquan.webp"/></div>\n'
        + '<div class="pg-item"><img alt="宝钢 H13 模具钢圆钢常备库存 · 车间实拍" class="zoomable" data-zh-cap="宝钢 H13 模具钢圆钢常备库存 · 车间实拍" loading="lazy" onclick="openLightbox(\'h13-stock-bars.webp\',this)" src="h13-stock-bars.webp"/></div>\n'
        + '</div>\n<p class="lp-caption">左：宝武特冶授权证明（关联公司上海禹鸿） · 右：宝钢 H13 圆钢常备库存（点击可放大）</p>\n'
        + "</div>\n</section>"
    )

    process = (
        '<section id="how-to-buy">\n<div class="container">\n'
        + lead_section(
            "HOW TO BUY",
            "H13 供货与合作流程",
            "从询价到交付，每个节点都有明确交付物。",
        )
        + "\n"
        + route_html([
            ("需求确认", "对齐牌号、规格、数量、供货状态与验收标准。"),
            ("供货方案", "退火圆钢直供、锻件改制或热处理态，按图纸与需求组合。"),
            ("生产与检验", "UT 探伤、金相检验与力学性能检测按确认的方案执行。"),
            ("交付与报告", "质保文件、检验报告与 UT 探伤报告随货，售后技术对接。"),
        ])
        + "\n</div>\n</section>"
    )

    faq_section = (
        '<section class="lp-alt" id="faq">\n<div class="container">\n'
        + lead_section("FAQ", "H13 模具钢采购 · 常见问题")
        + "\n"
        + faq_html(faqs)
        + "\n</div>\n</section>"
    )

    related = (
        '<section id="related">\n<div class="container">\n'
        + lead_section("KEEP EXPLORING", "继续了解胜达")
        + "\n"
        + related_html([
            ("h13.html", "📘", "H13 产品详情", "供货形态、牌号对照、检测项目与完整产品说明。", "查看产品页 →"),
            ("insights/h13-1-2344-skd61-difference.html", "🧪", "H13、1.2344、SKD61 牌号对照", "四套标准的化学成分、性能特点与选材要点。", "阅读文章 →"),
            ("insights/ut-acceptance-criteria.html", "🔎", "锻件 UT 验收标准怎么定", "GB/T 6402、ASTM A388、EN 10228-3、JIS G 0587 对比。", "阅读文章 →"),
        ])
        + "\n</div>\n</section>"
    )

    cta = cta_section(
        "REQUEST A QUOTATION",
        "把 H13 规格发过来，获取供货方案与报价",
        "请附上图纸或尺寸、牌号、供货状态、数量及验收要求；我们会按你的需求确认材料、工艺与交付。",
        "在线询价 →",
        "发邮件询价 →",
        "H13 模具钢报价",
        '电话：<a href="tel:17756343718">177 5634 3718</a>（微信同号） · <a href="tel:18930646778">189 3064 6778</a>（微信同号） · <a href="mailto:sales@lxshengda.com">sales@lxshengda.com</a>',
    )

    desc = "H13 模具钢供应商：依托关联公司宝武特钢工模具钢授权经销资质，供应正品宝钢 H13 退火圆钢、锻件毛坯与热处理态产品，配套金相、力学与 UT 探伤报告，锻造热处理机加工一体化。"
    return dict(
        lang="zh",
        slug=slug,
        title="H13 模具钢供应商｜宝钢渠道 · 圆钢 · 锻件 · 热处理 | 郎溪胜达",
        desc=desc,
        keywords="H13模具钢供应商,H13模具钢厂家,宝钢H13,H13圆钢,H13锻件,H13热处理,4Cr5MoSiV1,SKD61,1.2344",
        og_image="/h13-stock-bars.webp",
        main_html=hero + why + applications + glance + process + faq_section + related + cta,
        faqs=faqs,
        product_ld=product_ld,
        breadcrumb=breadcrumb,
    )


# =====================================================================
# H13 die steel supplier — English
# =====================================================================
def h13_en():
    slug = "h13-die-steel-supplier.html"
    faqs = [
        (
            "Do you supply genuine Baosteel H13?",
            "Yes. Our affiliated company Shanghai Yuhong Mould Materials Co., Ltd. holds the Baowu Special Metallurgy die steel distribution authorization. We supply genuine Baosteel H13 round bars, forgings and heat-treated products with quality documents.",
        ),
        (
            "Can you quote 4Cr5MoSiV1, SKD61 or 1.2344 from my drawing?",
            "Yes. H13 is the AISI designation; 4Cr5MoSiV1 is the GB/T 1299 grade, SKD61 the JIS grade and 1.2344 the DIN grade. We review your drawing and confirm the supply against the grade, standard and technical requirements you specify.",
        ),
        (
            "What supply forms and finishing options are available?",
            "We offer annealed round bars, forged blanks or rough-machined parts, and heat-treated products. Bar cutting, forging and machining can be arranged to drawing; final dimensions, tolerances and delivery condition are confirmed before the order.",
        ),
        (
            "Which inspections can be included?",
            "Metallographic examination to NADCA #207, SEP 1614 and VDG ASA covers non-metallic inclusions, grain size and annealed structure. Tensile testing follows GB/T 228.1-2021, and UT inspection with reports is included.",
        ),
        (
            "What do you need to prepare an H13 quotation?",
            "Send the drawing or dimensions, grade and standard, supply condition, quantity, and required inspection items or UT acceptance level. The delivery destination and required date also help us propose a complete supply plan.",
        ),
        (
            "How should a buyer select an H13 die-steel forging supplier?",
            "H13 is a widely used hot-work die steel. Start with channel traceability, then check inspection and delivery capability. Shengda supplies Baosteel H13 through the Baowu Special Metallurgy authorization held by its affiliated company Shanghai Yuhong Mould Materials Co., Ltd. Inspection can include metallography to NADCA #207, SEP 1614 and VDG ASA, tensile testing to GB/T 228.1-2021, and UT with reports. Ask for mill certificates matching the order batch, and confirm the supply form — annealed round bars, forged blanks/blocks or heat-treated parts — plus cutting, forging and machining scope.",
        ),
        (
            "Does Shengda itself hold the Baowu Special Metallurgy authorization?",
            "No. The Baowu Special Metallurgy round-bar user authorization (No. BT2627-140YX, valid until 28 February 2027) is held by affiliated company Shanghai Yuhong Mould Materials Co., Ltd.; Langxi Shengda is not the authorization holder. We supply genuine Baosteel H13 through that authorized channel and can provide the corresponding quality documents.",
        ),
        (
            "Where are Shengda's H13 forgings produced?",
            "The production base is at No. 10 Suogeng Road, Langxi Economic Development Zone, Xuancheng, Anhui, China, covering about 20,000 m². Forging, heat treatment, UT inspection and precision machining are integrated there. Baosteel H13 is supplied through the Baowu Special Metallurgy authorization held by affiliated company Shanghai Yuhong Mould Materials Co., Ltd.",
        ),
    ]
    breadcrumb = [
        ("Home", SITE + "/en/"),
        ("Products", SITE + "/en/products.html"),
        ("H13 Die Steel Supplier", SITE + "/en/" + slug),
    ]
    product_ld = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": "H13 Die Steel Supply — Round Bars, Forgings and Heat-Treated Products",
        "alternateName": "H13 / 4Cr5MoSiV1 / SKD61 / 1.2344 hot-work die steel",
        "image": [
            SITE + "/h13-stock-bars.webp",
            SITE + "/products-collage.webp",
            SITE + "/cert-baowu-shouquan.webp",
        ],
        "description": "Genuine Baosteel H13 die steel supply: annealed round bars, forged blocks and blanks, and heat-treated products with metallographic, tensile and UT inspection reports.",
        "brand": {"@type": "Brand", "name": "Langxi Shengda Forging / Shanghai Yuhong Mould Materials"},
        "manufacturer": {
            "@type": "Organization",
            "name": "Langxi Shengda Forging Co., Ltd.",
            "url": SITE + "/en/",
        },
        "material": "H13 hot-work die steel (4Cr5MoSiV1 / SKD61 / 1.2344)",
        "category": "Die steel supplier / Hot-work tool steel",
    }
    hero = hero_html(
        "en", slug,
        tag="Genuine Baosteel channel · Forging / Heat Treatment / Precision Machining",
        h1='H13 Die Steel Supplier<br><span class="hl">for Hot-Work Dies &amp; Tooling</span>',
        lead="Sourcing H13 for die-casting, hot forging or extrusion tooling? Langxi Shengda supplies genuine Baosteel H13 through our affiliated company's Baowu Special Metallurgy die steel distribution authorization — annealed round bars, forged blocks and heat-treated parts, backed by metallographic, mechanical and UT reports.",
        chips=[
            "<b>H13</b> · 4Cr5MoSiV1 · SKD61 · 1.2344",
            "<b>Metallography</b> NADCA #207 / SEP 1614 / VDG ASA",
            "<b>Tensile test</b> GB/T 228.1-2021",
            "<b>ISO 9001 / 14001 / 45001</b>",
        ],
        buttons=[
            '<a class="btn btn-primary" href="contact.html#inquiryForm">Request an H13 quote →</a>',
            '<a class="btn btn-ghost" href="h13.html">See the H13 product page</a>',
        ],
        crumb=[("Home", "./"), ("Products", "products.html")],
        crumb_label="H13 Die Steel Supplier",
        rfq_kicker="RFQ Checklist",
        rfq_title="What to send for a faster H13 quotation",
        rfq_items=[
            "Application: die-casting, hot forging, extrusion or other hot-work tooling",
            "Size and quantity: bar diameter, block dimensions, piece weight or count",
            "Supply condition: annealed bar, forged blank or heat-treated product",
            "Acceptance: grade standard, UT level, metallographic or tensile requirements",
        ],
        rfq_subject="H13 die steel RFQ",
        rfq_note="Drawings, size lists and technical specifications are welcome.",
    )

    why = (
        '<section class="lp-alt" id="why-shengda">\n<div class="container">\n'
        + lead_section(
            "WHY SHENGDA",
            "An H13 supplier that controls material and processing",
            "From the authorized steel channel to the inspection report, one accountable supply chain.",
        )
        + "\n"
        + adv_grid([
            (
                "Genuine Baosteel channel",
                "Our affiliated company, Shanghai Yuhong Mould Materials Co., Ltd., holds a Baowu Special Steel die steel distribution authorization. We supply genuine Baosteel H13 with traceable quality documents.",
            ),
            (
                "Metallography in the quality plan",
                "Non-metallic inclusions, grain size and annealed structure are examined to NADCA #207, SEP 1614 and VDG ASA — not judged by appearance alone.",
            ),
            (
                "Mechanical data, not guesswork",
                "Tensile testing to GB/T 228.1-2021 quantifies material condition, so each batch can be checked against the agreed acceptance criteria.",
            ),
            (
                "One integrated supply chain",
                "Bar cutting, forging, heat treatment, machining and UT inspection can be handled in one place — fewer subcontract steps and less transfer risk.",
            ),
        ])
        + '\n<p class="lp-center-note">20,000 m² production base in Langxi, Anhui · Forging, heat treatment and precision machining under one roof · ISO 9001 / 14001 / 45001</p>\n'
        + "</div>\n</section>"
    )

    applications = (
        '<section class="prod-band" id="applications">\n<div class="container">\n'
        + lead_section(
            "H13 APPLICATIONS",
            "H13 for die-casting, hot forging and extrusion tooling",
            "A chromium-molybdenum-vanadium hot-work die steel for high-temperature, high-load tooling.",
        )
        + "\n"
        + app_grid([
            ("🧊", "Die-casting dies", "Cavities and cores for aluminium, magnesium and zinc die-casting, where red hardness and thermal fatigue resistance matter."),
            ("🔨", "Hot forging &amp; extrusion dies", "Hot forging dies, extrusion dies and hot stamping tools under repeated thermal and mechanical loads."),
            ("⚙️", "Precision moulds", "Precision forming tools and fixtures that demand dimensional stability and surface quality."),
        ])
        + "\n</div>\n</section>"
    )

    glance = (
        '<section class="lp-alt" id="h13-at-a-glance">\n<div class="container">\n'
        + lead_section(
            "H13 AT A GLANCE",
            "H13 die steel supply at a glance",
            "Supply is organised around your drawing and acceptance terms — form, condition and inspection are confirmed item by item.",
        )
        + "\n"
        + data_table(
            ["Buyer checkpoint", "What Shengda supplies"],
            [
                ["Grade designations", "H13 (AISI) · 4Cr5MoSiV1 (GB/T 1299) · SKD61 (JIS) · 1.2344 / X40CrMoV5-1 (DIN)"],
                ["Supply forms", "Annealed round bar · Forged blocks and blanks · Rough-machined parts · Heat-treated products"],
                ["Typical applications", "Die-casting dies · Hot forging dies · Extrusion dies · Hot stamping tools · Precision moulds"],
                ["Metallography", "NADCA #207 / SEP 1614 / VDG ASA — non-metallic inclusions, grain size and annealed structure"],
                ["Mechanical testing", "GB/T 228.1-2021 tensile test"],
                ["Dispatch documents", "Mill certificate, inspection report, UT report and mechanical test data"],
            ],
        )
        + '\n<p class="grade-note">※ Grade cross-references are for selection reference only. Final acceptance follows the standard, chemical composition and quality documents agreed in the contract.</p>\n'
        + '<p class="lp-center-note"><a href="h13.html">View the full H13 product page →</a> · <a href="insights/h13-vs-1-2344-vs-skd61.html">Read the H13 grade equivalence guide →</a></p>\n'
        + '<div class="product-gallery lp-gallery">\n'
        + '<div class="pg-item"><img alt="Baowu Special Metallurgy die steel authorization held by Shanghai Yuhong Mould Materials" class="zoomable" data-en-cap="Baowu Special Metallurgy die steel authorization held by our affiliated company Shanghai Yuhong Mould Materials" loading="lazy" onclick="openLightbox(\'../cert-baowu-shouquan.webp\',this)" src="../cert-baowu-shouquan.webp"/></div>\n'
        + '<div class="pg-item"><img alt="Baosteel H13 die steel round bars in stock" class="zoomable" data-en-cap="Baosteel H13 die steel round bars in stock in our workshop" loading="lazy" onclick="openLightbox(\'../h13-stock-bars.webp\',this)" src="../h13-stock-bars.webp"/></div>\n'
        + '</div>\n<p class="lp-caption">Left: Baowu Special Metallurgy authorization held by our affiliated company · Right: Baosteel H13 round bars in stock (click to enlarge)</p>\n'
        + "</div>\n</section>"
    )

    process = (
        '<section id="how-to-buy">\n<div class="container">\n'
        + lead_section(
            "HOW TO BUY",
            "From H13 inquiry to delivery in four steps",
            "Every step has a clear deliverable.",
        )
        + "\n"
        + route_html([
            ("Requirement confirmation", "Align grade, size, quantity, supply condition and acceptance criteria item by item."),
            ("Supply proposal", "Annealed bar, forged blanks or heat-treated product — combined around your drawing and requirements."),
            ("Production &amp; inspection", "UT inspection, metallographic examination and tensile testing are carried out to the agreed plan."),
            ("Delivery &amp; reports", "Mill certificates, inspection reports and UT reports ship with the goods; technical support follows."),
        ])
        + "\n</div>\n</section>"
    )

    faq_section = (
        '<section class="lp-alt" id="faq">\n<div class="container">\n'
        + lead_section("FAQ", "H13 die steel purchasing — frequently asked questions")
        + "\n"
        + faq_html(faqs)
        + "\n</div>\n</section>"
    )

    related = (
        '<section id="related">\n<div class="container">\n'
        + lead_section("KEEP EXPLORING", "More on H13 and forging quality")
        + "\n"
        + related_html([
            ("h13.html", "📘", "H13 Die Steel — product page", "Supply forms, grade reference, inspection scope and full product details.", "View product page →"),
            ("insights/h13-vs-1-2344-vs-skd61.html", "🧪", "H13 vs 1.2344 vs SKD61", "Grade equivalence, chemical composition and selection notes.", "Read the guide →"),
            ("insights/ut-acceptance-criteria-forgings.html", "🔎", "UT acceptance criteria for forgings", "GB/T 6402, ASTM A388, EN 10228-3 and JIS G 0587 compared.", "Read the guide →"),
        ])
        + "\n</div>\n</section>"
    )

    cta = cta_section(
        "REQUEST A QUOTATION",
        "Send your H13 drawing or size list — let's price your requirement",
        "Share the grade, shape, quantity and acceptance requirements. We will confirm the material, process and delivery in a supply proposal and quotation.",
        "Request an H13 quote →",
        "Email your RFQ →",
        "H13 die steel RFQ",
        'Phone / WeChat: <a href="tel:+8617756343718">+86 177 5634 3718</a> · <a href="tel:+8618930646778">+86 189 3064 6778</a> · <a href="mailto:sales@lxshengda.com">sales@lxshengda.com</a>',
    )

    desc = "H13 die steel supplier: annealed round bars, forged blocks and heat-treated parts from the Baosteel channel, with metallography, tensile and UT reports."
    return dict(
        lang="en",
        slug=slug,
        title="H13 Die Steel Supplier | Genuine Baosteel Channel | Shengda",
        desc=desc,
        keywords="H13 die steel supplier, H13 die steel manufacturer, Baosteel H13, H13 round bar, H13 forged blocks, H13 heat treatment, 4Cr5MoSiV1, SKD61, 1.2344, hot work die steel supplier China",
        og_image="/h13-stock-bars.webp",
        main_html=hero + why + applications + glance + process + faq_section + related + cta,
        faqs=faqs,
        product_ld=product_ld,
        breadcrumb=breadcrumb,
    )


# =====================================================================
# Flywheel rotor forging manufacturer — 中文
# =====================================================================
def flywheel_zh():
    slug = "flywheel-rotor-forging-manufacturer.html"
    faqs = [
        (
            "可以按我们的图纸定制飞轮储能转子吗？",
            "可以。支持来图来样定制，按客户确认的规格、材料与验收标准组织锻造、调质热处理与精密加工；特殊要求会在技术评审阶段逐项确认。",
        ),
        (
            "如何保证飞轮转子的内部质量？",
            "从原材料复验到成品执行全流程 UT 超声波探伤；关键转子件中心取样并进行高周疲劳验证，配合化学成分与力学性能检测。批批留痕、可追溯，检测报告随货交付。",
        ),
        (
            "飞轮转子的疲劳验证做到了什么程度？",
            "中心取样试样按 GB/T 3075-2021 做应力控制疲劳试验：最大应力 700 MPa、应力比 0.25、正弦波加载，全部试样循环 10,000,000 周次未断裂，判定通过。",
        ),
        (
            "飞轮储能转子锻件用什么材料？",
            "可为飞轮储能装置供应转子锻件、转轴及配套盘件，采用的转子用钢包括 25Cr2Ni4MoV；具体材料按客户图纸和技术条件确认，也可评审其它材质。",
        ),
        (
            "询价飞轮转子需要提供什么？",
            "请提供图纸或技术条件、尺寸与公差、材质、数量或单重、UT 标准与等级、取样位置、疲劳或力学试验要求，以及交货状态和目的地。",
        ),
        (
            "飞轮储能转子锻件厂家怎么选？",
            "飞轮储能转子在高速旋转工况下工作，选厂家时要核对材料、内部质量和疲劳验证，不要只看常规力学性能。胜达可按图供应飞轮储能转子、转轴及配套盘件，转子用钢包括 25Cr2Ni4MoV；关键转子中心取样按 GB/T 3075-2021 进行应力控制疲劳试验，最大应力 700 MPa、应力比 0.25、正弦波加载，全部试样循环 10,000,000 周次未断裂；全流程 UT，化学成分、力学与 UT 报告随货。",
        ),
        (
            "飞轮储能转子锻件在哪里生产？",
            "生产基地位于安徽省宣城市郎溪经济开发区索埂路10号，厂区约20,000平方米；可来图定制飞轮储能转子、转轴及配套盘件，关键转子中心取样进行高周疲劳验证，全流程 UT，检测报告随货。",
        ),
    ]
    breadcrumb = [
        ("首页", SITE + "/"),
        ("产品介绍", SITE + "/products.html"),
        ("飞轮储能转子锻件厂家", SITE + "/" + slug),
    ]
    product_ld = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": "飞轮储能转子锻件 — 按图定制",
        "alternateName": "飞轮转子锻件 / 储能飞轮转子 / flywheel rotor forging",
        "image": [SITE + "/rotor-full.webp", SITE + "/fatigue-report-1.webp"],
        "description": "按图定制飞轮储能转子锻件、转轴及配套盘件，材质覆盖 25Cr2Ni4MoV 等转子用钢；中心取样高周疲劳 10⁷ 周次验证通过，全流程 UT 探伤，报告随货。",
        "brand": {"@type": "Brand", "name": "Langxi Shengda Forging / 郎溪胜达锻造"},
        "manufacturer": {
            "@type": "Organization",
            "name": "郎溪胜达锻造有限公司",
            "url": SITE + "/",
        },
        "material": "25Cr2Ni4MoV 等转子用钢",
        "category": "飞轮储能转子锻件厂家 / 定制锻件",
    }
    hero = hero_html(
        "zh", slug,
        tag="飞轮储能 · 按图定制 · 转子锻件一体化制造",
        h1='飞轮储能转子锻件厂家<br><span class="hl">按图定制 · 从锻造到精加工一体化</span>',
        lead="正在为飞轮储能项目寻找可靠的转子锻件厂家？我们从锻造、调质热处理到精密加工全流程自制，核心转子件已批量交付国内头部飞轮储能厂商；中心取样高周疲劳 10⁷ 周次验证通过，全流程 UT 探伤，报告随货。",
        chips=[
            "<b>10⁷ 周次</b> 中心取样高周疲劳验证",
            "<b>全流程 UT</b> 超声波探伤",
            "<b>25Cr2Ni4MoV</b> 等转子用钢",
            "<b>ISO 9001 / 14001 / 45001</b>",
        ],
        buttons=[
            '<a class="btn btn-primary" href="contact.html#inquiryForm">获取转子方案与报价 →</a>',
            '<a class="btn btn-ghost" href="flywheel-rotor.html">查看飞轮转子产品页</a>',
        ],
        crumb=[("首页", "./"), ("产品介绍", "products.html")],
        crumb_label="飞轮储能转子锻件厂家",
        rfq_kicker="RFQ Checklist",
        rfq_title="飞轮转子询价，请准备这 4 项",
        rfq_items=[
            "应用与工况：飞轮储能系统的安装部位、转速与受力要求",
            "图纸或技术条件：外形尺寸、公差、关键部位与取样位置",
            "材质与检测：25Cr2Ni4MoV 等转子用钢、力学性能、UT 等级与疲劳要求",
            "数量与交期：件数、单件重量、交货状态与期望交期",
        ],
        rfq_subject="飞轮转子锻件报价",
        rfq_note="可按客户技术条件约定取样位置、探伤等级与疲劳判据。",
    )

    why = (
        '<section class="prod-band" id="why-forged">\n<div class="container">\n'
        + lead_section(
            "WHY FORGED ROTORS",
            "为高速旋转而生的锻件质量",
            "飞轮转子以高速旋转储存动能，对材料组织致密度、均匀性与疲劳可靠性要求苛刻，锻造是公认的优选成形方式。",
        )
        + "\n"
        + app_grid([
            ("🧱", "组织致密 · 流线完整", "整体锻造成形消除铸态缺陷，金属流线沿受力方向连续分布，为高速旋转工况提供可靠母材。"),
            ("🔬", "疲劳可靠 · 数据验证", "关键转子件中心取样，按 GB/T 3075-2021 做应力控制疲劳试验：最大应力 700 MPa、应力比 0.25、正弦波加载，全部试样 10,000,000 周次未断裂。"),
            ("🔎", "全流程 UT · 批批可追溯", "从原材料复验到成品逐工序超声波探伤，配合化学成分与力学性能检测，批批留痕、报告随货。"),
        ])
        + "\n</div>\n</section>"
    )

    snapshot = (
        '<section class="lp-alt" id="supply-snapshot">\n<div class="container">\n'
        + lead_section(
            "SUPPLY SNAPSHOT",
            "飞轮储能转子锻件供货速览",
            "从转子到配套件，按图纸或技术条件组织制造与验收。",
        )
        + "\n"
        + data_table(
            ["项目", "胜达的供货与验证范围"],
            [
                ["产品范围", "飞轮转子锻件、转轴及配套盘件；支持来图来样定制"],
                ["材料", "覆盖 25Cr2Ni4MoV 等转子用钢；按客户技术条件组织生产与复验"],
                ["应用场景", "电网调频 · 轨道交通再生制动 · 工业 UPS 与数据中心备用电源"],
                ["制造路线", "来料复验 → 锻造成形 → 调质热处理 → UT 与疲劳验证 → 精加工终检"],
                ["疲劳验证", "中心取样；GB/T 3075-2021；最大应力 700 MPa；应力比 0.25；正弦波加载；全部试样 10,000,000 周次未断裂"],
                ["随货文件", "质保书、力学性能报告与 UT 探伤报告"],
            ],
        )
        + '\n<p class="grade-note">※ 疲劳数据对应上述试验条件与试样；项目验收要求请在询价时注明。</p>\n'
        + '<p class="lp-center-note"><a href="flywheel-rotor.html">查看完整飞轮转子产品页与试验报告 →</a> · <a href="25cr2ni4mov-forgings.html">查看 25Cr2Ni4MoV 锻件 →</a></p>\n'
        + '<div class="product-gallery lp-gallery">\n'
        + '<div class="pg-item"><img alt="飞轮储能转子锻件（含阶梯轴）" class="zoomable" data-zh-cap="飞轮储能转子锻件（含阶梯轴）" loading="lazy" onclick="openLightbox(\'rotor-full.webp\',this)" src="rotor-full.webp"/></div>\n'
        + '<div class="pg-item"><img alt="应力控制疲劳试验报告（GB/T 3075-2021）· 6 件试样全部 10⁷ 周次未断" class="zoomable" data-zh-cap="应力控制疲劳试验报告（GB/T 3075-2021）· 6 件试样全部 10⁷ 周次未断" loading="lazy" onclick="openLightbox(\'fatigue-report-1.webp\',this)" src="fatigue-report-1.webp"/></div>\n'
        + '</div>\n<p class="lp-caption">左：飞轮储能转子锻件 · 右：高周疲劳试验报告（点击可放大）</p>\n'
        + "</div>\n</section>"
    )

    process = (
        '<section id="quality-route">\n<div class="container">\n'
        + lead_section(
            "FROM INGOT TO FINISHED ROTOR",
            "从钢锭到成品 · 全流程质量管控",
            "每一道工序数据留痕，让每件飞轮储能转子锻件可验证、可追溯。",
        )
        + "\n"
        + route_html([
            ("来料复验", "钢锭 / 原材料按炉复验，成分与纯净度源头把关。"),
            ("锻造成形", "整体锻造成形，获得致密组织与合理流线分布。"),
            ("调质热处理", "整体调质，实现强度与韧性的可靠匹配。"),
            ("UT + 疲劳验证", "全流程超声波探伤，关键部位中心取样高周疲劳验证。"),
            ("精加工终检", "精密加工至成品尺寸，逐件检验、报告随货交付。"),
        ])
        + "\n</div>\n</section>"
    )

    faq_section = (
        '<section class="lp-alt" id="faq">\n<div class="container">\n'
        + lead_section("FAQ", "飞轮储能转子锻件采购 · 常见问题")
        + "\n"
        + faq_html(faqs)
        + "\n</div>\n</section>"
    )

    related = (
        '<section id="related">\n<div class="container">\n'
        + lead_section("KEEP EXPLORING", "继续了解胜达")
        + "\n"
        + related_html([
            ("flywheel-rotor.html", "📘", "飞轮转子产品详情", "应用场景、质量管控、疲劳试验报告与完整产品说明。", "查看产品页 →"),
            ("25cr2ni4mov-forgings.html", "🧪", "25Cr2Ni4MoV 锻件", "转子、轴类、饼环类锻件的供货范围、成分与验收要点。", "查看采购页 →"),
            ("insights/flywheel-rotor-forging-specification.html", "📄", "飞轮转子锻件技术要求", "材料、冶炼、探伤、取样与高周疲劳验收的采购要点。", "阅读文章 →"),
        ])
        + "\n</div>\n</section>"
    )

    cta = cta_section(
        "REQUEST A ROTOR QUOTATION",
        "把转子图纸或技术条件发给我们",
        "说明尺寸、材质、数量与验收要求；我们会按项目确认可制造性、检验方案与交付。",
        "获取转子方案与报价 →",
        "发邮件询价 →",
        "飞轮转子锻件报价",
        '电话：<a href="tel:17756343718">177 5634 3718</a>（微信同号） · <a href="tel:18930646778">189 3064 6778</a>（微信同号） · <a href="mailto:sales@lxshengda.com">sales@lxshengda.com</a>',
    )

    desc = "飞轮储能转子锻件厂家：按图定制飞轮转子、转轴及配套盘件，材质覆盖 25Cr2Ni4MoV 等转子用钢。中心取样高周疲劳 10⁷ 周次验证通过，全流程 UT 探伤，已批量交付国内头部飞轮储能厂商。"
    return dict(
        lang="zh",
        slug=slug,
        title="飞轮储能转子锻件厂家｜10⁷ 周次疲劳验证 · 全流程 UT | 郎溪胜达",
        desc=desc,
        keywords="飞轮储能转子锻件厂家,飞轮转子锻件,飞轮转子锻造厂家,储能飞轮锻件定制,25Cr2Ni4MoV飞轮转子,飞轮转子加工,高周疲劳试验,超声波探伤",
        og_image="/rotor-full.webp",
        main_html=hero + why + snapshot + process + faq_section + related + cta,
        faqs=faqs,
        product_ld=product_ld,
        breadcrumb=breadcrumb,
    )


# =====================================================================
# Flywheel rotor forging manufacturer — English
# =====================================================================
def flywheel_en():
    slug = "flywheel-rotor-forging-manufacturer.html"
    faqs = [
        (
            "Can you manufacture flywheel rotors to our drawing?",
            "Yes. We support build-to-drawing and build-to-sample customisation. Forging, quench-and-temper heat treatment and precision machining are organised to your specified size, material and acceptance standard; special requirements are confirmed during technical review.",
        ),
        (
            "How do you ensure the internal quality of rotor forgings?",
            "Full-process UT inspection runs from incoming material to the finished part. Critical rotors are centre-sampled for high-cycle fatigue verification, together with chemical and mechanical testing. Each batch is traceable and shipped with inspection reports.",
        ),
        (
            "What fatigue performance has been verified?",
            "Centre-sampled specimens passed 10,000,000 cycles without failure under stress-controlled testing to GB/T 3075-2021: maximum stress 700 MPa, stress ratio 0.25 and sine-wave loading.",
        ),
        (
            "What material is used for flywheel energy storage rotor forgings?",
            "Shengda supplies flywheel rotor forgings, rotor shafts and matching discs in rotor steels including 25Cr2Ni4MoV. The final material grade is confirmed against the drawing and technical conditions; other grades can be reviewed.",
        ),
        (
            "What do you need to quote a custom flywheel rotor?",
            "Send the drawing or technical specification, dimensions and tolerances, material grade, quantity or piece weight, UT standard and acceptance level, sampling location, fatigue or mechanical test requirements, delivery condition and destination.",
        ),
        (
            "How should a buyer select a flywheel rotor forging manufacturer?",
            "Flywheel energy storage rotors operate at high speed, so check material, internal quality and fatigue verification, not only routine mechanical properties. Shengda supplies flywheel rotor forgings, rotor shafts and matching discs to drawing, with rotor steels including 25Cr2Ni4MoV. Critical rotors are centre-sampled and stress-controlled fatigue tested to GB/T 3075-2021 at 700 MPa maximum stress, stress ratio 0.25 and sine-wave loading; all specimens completed 10,000,000 cycles without failure. UT runs throughout the process, and chemical, mechanical and UT reports ship with each lot.",
        ),
        (
            "Where are Shengda's flywheel rotor forgings produced?",
            "Production is at the company's plant at No. 10 Suogeng Road, Langxi Economic Development Zone, Xuancheng, Anhui, China, on a site of about 20,000 m². Flywheel energy storage rotors, rotor shafts and matching discs are made to drawing; critical rotors are centre-sampled for high-cycle fatigue verification and receive full-process UT, with inspection reports shipped with each lot.",
        ),
    ]
    breadcrumb = [
        ("Home", SITE + "/en/"),
        ("Products", SITE + "/en/products.html"),
        ("Flywheel Rotor Forging Manufacturer", SITE + "/en/" + slug),
    ]
    product_ld = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": "Flywheel Rotor Forgings — Custom Manufacturer for Energy Storage",
        "alternateName": "Flywheel energy storage rotor forgings / flywheel rotor forging manufacturer",
        "image": [SITE + "/rotor-full.webp", SITE + "/fatigue-report-1.webp"],
        "description": "Custom flywheel energy storage rotor forgings, rotor shafts and matching discs, made to drawing in rotor steels including 25Cr2Ni4MoV. Centre-sampled 10-million-cycle high-cycle fatigue test passed; full-process UT inspection.",
        "brand": {"@type": "Brand", "name": "Langxi Shengda Forging"},
        "manufacturer": {
            "@type": "Organization",
            "name": "Langxi Shengda Forging Co., Ltd.",
            "url": SITE + "/en/",
        },
        "material": "25Cr2Ni4MoV and other rotor steels",
        "category": "Flywheel rotor forging manufacturer / Custom forgings",
    }
    hero = hero_html(
        "en", slug,
        tag="Flywheel energy storage · Build-to-drawing rotor forgings · Integrated manufacturing",
        h1='Flywheel Rotor Forging Manufacturer<br><span class="hl">Forged for High-Speed Energy Storage</span>',
        lead="Looking for a reliable manufacturer of flywheel rotor forgings? We forge, quench-and-temper and precision-machine custom rotors in one integrated process. Core rotor parts are series-supplied to leading domestic flywheel manufacturers, with centre-sampled 10⁷-cycle high-cycle fatigue verified and full-process UT inspection.",
        chips=[
            "<b>10⁷ cycles</b> centre-sampled fatigue test passed",
            "<b>Full-process UT</b> ultrasonic inspection",
            "<b>25Cr2Ni4MoV</b> and other rotor steels",
            "<b>ISO 9001 / 14001 / 45001</b>",
        ],
        buttons=[
            '<a class="btn btn-primary" href="contact.html#inquiryForm">Request a rotor quotation →</a>',
            '<a class="btn btn-ghost" href="flywheel-rotor.html">View the rotor product page</a>',
        ],
        crumb=[("Home", "./"), ("Products", "products.html")],
        crumb_label="Flywheel Rotor Forging Manufacturer",
        rfq_kicker="RFQ Checklist",
        rfq_title="What to send for a flywheel rotor quotation",
        rfq_items=[
            "Application: position in the flywheel system, speed and loading conditions",
            "Drawing or technical specification: dimensions, tolerances, critical features and sampling location",
            "Material and testing: 25Cr2Ni4MoV or other rotor steel, mechanical properties, UT level and fatigue requirements",
            "Quantity and delivery: piece count, unit weight, delivery condition and required date",
        ],
        rfq_subject="Flywheel rotor forging RFQ",
        rfq_note="Sampling location, UT acceptance level and fatigue criteria can be confirmed against your technical conditions.",
    )

    why = (
        '<section class="prod-band" id="why-forged">\n<div class="container">\n'
        + lead_section(
            "WHY FORGED ROTORS",
            "Forged for high-speed rotating service",
            "Flywheel rotors store kinetic energy at high speed. Dense, homogeneous structure and fatigue reliability are essential — forging is the preferred forming route.",
        )
        + "\n"
        + app_grid([
            ("🧱", "Dense structure, sound grain flow", "Integral forging closes casting porosity and follows the load path with continuous metal flow, providing a reliable base material for high-speed rotation."),
            ("🔬", "Fatigue verified with data", "Critical rotors are centre-sampled and stress-controlled fatigue tested to GB/T 3075-2021: max stress 700 MPa, stress ratio 0.25 and sine-wave loading. All specimens completed 10,000,000 cycles without failure."),
            ("🔎", "Full-process UT, lot traceability", "Ultrasonic inspection runs from incoming material through the finished part, along with chemical and mechanical testing. Every lot is traceable and shipped with reports."),
        ])
        + "\n</div>\n</section>"
    )

    snapshot = (
        '<section class="lp-alt" id="supply-snapshot">\n<div class="container">\n'
        + lead_section(
            "SUPPLY SNAPSHOT",
            "Flywheel rotor forging supply at a glance",
            "From rotor forgings to matching parts — manufactured and accepted to your drawing or technical conditions.",
        )
        + "\n"
        + data_table(
            ["Item", "What Shengda supplies and verifies"],
            [
                ["Product scope", "Flywheel rotor forgings, rotor shafts and matching discs; custom made to drawing or sample"],
                ["Materials", "Rotor steels including 25Cr2Ni4MoV; produced and re-tested to the customer's technical conditions"],
                ["Applications", "Grid frequency regulation · Rail regenerative braking · Industrial UPS and data-centre backup power"],
                ["Manufacturing route", "Incoming verification → forging → quench-and-temper heat treatment → UT and fatigue verification → finish machining and final inspection"],
                ["Fatigue verification", "Centre-sampled; GB/T 3075-2021; max stress 700 MPa; stress ratio 0.25; sine-wave loading; all specimens passed 10,000,000 cycles without failure"],
                ["Dispatch documents", "Quality certificates, mechanical test reports and UT inspection reports"],
            ],
        )
        + '\n<p class="grade-note">※ Fatigue data correspond to the tested specimens and conditions above. Please state project-specific acceptance requirements in your RFQ.</p>\n'
        + '<p class="lp-center-note"><a href="flywheel-rotor.html">View the full rotor product page and test reports →</a> · <a href="25cr2ni4mov-forgings.html">See 25Cr2Ni4MoV forgings →</a></p>\n'
        + '<div class="product-gallery lp-gallery">\n'
        + '<div class="pg-item"><img alt="Flywheel energy storage rotor forging with stepped shaft" class="zoomable" data-en-cap="Flywheel energy storage rotor forging with stepped shaft" loading="lazy" onclick="openLightbox(\'../rotor-full.webp\',this)" src="../rotor-full.webp"/></div>\n'
        + '<div class="pg-item"><img alt="Stress-controlled fatigue test report (GB/T 3075-2021) — all six specimens survived 10⁷ cycles" class="zoomable" data-en-cap="Stress-controlled fatigue test report (GB/T 3075-2021) — all six specimens survived 10⁷ cycles" loading="lazy" onclick="openLightbox(\'../fatigue-report-1.webp\',this)" src="../fatigue-report-1.webp"/></div>\n'
        + '</div>\n<p class="lp-caption">Left: flywheel rotor forging · Right: high-cycle fatigue test report (click to enlarge)</p>\n'
        + "</div>\n</section>"
    )

    process = (
        '<section id="quality-route">\n<div class="container">\n'
        + lead_section(
            "FROM INGOT TO FINISHED ROTOR",
            "From ingot to finished rotor — five-stage quality control",
            "Each stage leaves a record so every flywheel rotor forging is traceable and verifiable.",
        )
        + "\n"
        + route_html([
            ("Incoming verification", "Steel ingot and raw material are checked by heat for composition and cleanliness at the source."),
            ("Forging", "Integral forging develops a dense structure and a sound grain-flow pattern."),
            ("Quench-and-temper", "Through heat treatment delivers a reliable balance of strength and toughness."),
            ("UT + fatigue verification", "Full-process ultrasonic inspection; centre-sampled high-cycle fatigue verification on critical rotors."),
            ("Finish machining &amp; final inspection", "Precision machining to finished dimensions, piece-by-piece inspection, and reports delivered with the goods."),
        ])
        + "\n</div>\n</section>"
    )

    faq_section = (
        '<section class="lp-alt" id="faq">\n<div class="container">\n'
        + lead_section("FAQ", "Flywheel rotor forgings — purchasing FAQ")
        + "\n"
        + faq_html(faqs)
        + "\n</div>\n</section>"
    )

    related = (
        '<section id="related">\n<div class="container">\n'
        + lead_section("KEEP EXPLORING", "More on flywheel rotors and rotor steels")
        + "\n"
        + related_html([
            ("flywheel-rotor.html", "📘", "Flywheel Rotor Forgings — product page", "Applications, quality controls, fatigue test reports and full product details.", "View product page →"),
            ("25cr2ni4mov-forgings.html", "🧪", "25Cr2Ni4MoV Forgings", "Rotor, shaft, disc and ring supply scope, composition window and acceptance points.", "View the page →"),
            ("insights/forged-vs-cast-flywheel-rotor.html", "📄", "Forged vs Cast Flywheel Rotor", "Fatigue life, inspectability and why forging is preferred for rotors.", "Read the guide →"),
        ])
        + "\n</div>\n</section>"
    )

    cta = cta_section(
        "REQUEST A ROTOR QUOTATION",
        "Send us your rotor drawing or technical specification",
        "Tell us the dimensions, material, quantity and acceptance requirements. We will confirm manufacturability, inspection plan and delivery for your project.",
        "Request a rotor quotation →",
        "Email your RFQ →",
        "Flywheel rotor forging RFQ",
        'Phone / WeChat: <a href="tel:+8617756343718">+86 177 5634 3718</a> · <a href="tel:+8618930646778">+86 189 3064 6778</a> · <a href="mailto:sales@lxshengda.com">sales@lxshengda.com</a>',
    )

    desc = "Custom flywheel rotor forgings in 25Cr2Ni4MoV and other rotor steels. Centre-sampled 10-million-cycle fatigue test passed; full-process UT inspection."
    return dict(
        lang="en",
        slug=slug,
        title="Flywheel Rotor Forging Manufacturer | Energy Storage | Shengda",
        desc=desc,
        keywords="flywheel rotor forging manufacturer, flywheel energy storage rotor forgings, custom flywheel rotor forging, 25Cr2Ni4MoV flywheel rotor, rotor forging supplier, high cycle fatigue tested forgings, UT inspected rotor forgings",
        og_image="/rotor-full.webp",
        main_html=hero + why + snapshot + process + faq_section + related + cta,
        faqs=faqs,
        product_ld=product_ld,
        breadcrumb=breadcrumb,
    )


# =====================================================================
# 25Cr2Ni4MoV forgings — 中文
# =====================================================================
def crni_zh():
    slug = "25cr2ni4mov-forgings.html"
    faqs = [
        (
            "25Cr2Ni4MoV 是国标牌号吗？",
            "不是。它不在 GB/T 3077 的牌号表里，而是汽轮机、飞轮储能等行业长期沿用的技术条件牌号，通常按行业技术条件或供需双方技术协议订货。",
        ),
        (
            "42CrMo 或 40CrNiMoA 可以替代 25Cr2Ni4MoV 吗？",
            "不能简单替代。25Cr2Ni4MoV 的镍含量更高，大截面心部性能与低温韧性储备不同；替代必须经过等强度、等韧性设计校核，用低镍钢顶替大截面高应力转子风险很大。",
        ),
        (
            "可提供哪些锻件形态和交货状态？",
            "可供应轴类、饼环类、转子类及异形锻件；交货状态可按技术协议约定为调质态或正火加回火态。",
        ),
        (
            "随批可以提供哪些检测文件？",
            "可按客户技术条件提供化学成分、力学性能与 UT 超声波探伤报告，并配合确认取样位置、验收指标与复验方式。",
        ),
        (
            "如何开始询价 25Cr2Ni4MoV 锻件？",
            "请发送图纸或粗加工尺寸、技术条件、数量与单重、交货状态以及 UT 和性能验收要求。我们会在技术评审时确认可制造性、取样与检验方案，再给出报价。",
        ),
    ]
    breadcrumb = [
        ("首页", SITE + "/"),
        ("产品介绍", SITE + "/products.html"),
        ("25Cr2Ni4MoV 锻件厂家", SITE + "/" + slug),
    ]
    product_ld = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": "25Cr2Ni4MoV 锻件 — 转子、轴类、饼环类定制",
        "alternateName": "25Cr2Ni4MoV forgings / Cr-Ni-Mo-V 高强韧性合金结构钢锻件",
        "image": [SITE + "/rotor-body.webp", SITE + "/products-collage.webp"],
        "description": "按图纸和客户技术条件定制 25Cr2Ni4MoV 轴类、饼环类、转子类及异形锻件，配套锻造、热处理与机械加工，随批提供化学成分、力学性能与 UT 超声波探伤报告。",
        "brand": {"@type": "Brand", "name": "Langxi Shengda Forging / 郎溪胜达锻造"},
        "manufacturer": {
            "@type": "Organization",
            "name": "郎溪胜达锻造有限公司",
            "url": SITE + "/",
        },
        "material": "25Cr2Ni4MoV",
        "category": "合金结构钢锻件 / 转子、轴类、饼环类锻件",
    }
    hero = hero_html(
        "zh", slug,
        tag="Cr-Ni-Mo-V 系高强韧性锻件 · 按技术条件定制",
        h1='25Cr2Ni4MoV 锻件厂家<br><span class="hl">转子 · 轴类 · 饼环锻件，按图定制</span>',
        lead="25Cr2Ni4MoV 是用于大截面、高应力旋转部件的高级优质 Cr-Ni-Mo-V 系合金结构钢。我们按图纸和客户技术条件，锻造、热处理并加工 25Cr2Ni4MoV 轴类、饼环类、转子类及异形锻件，随批提供化学成分、力学性能与 UT 超声波探伤报告。",
        chips=[
            "<b>大截面</b> 高应力转子用钢",
            "<b>轴类 / 饼环 / 异形</b> 按图定制",
            "<b>化学成分 · 力学性能 · UT</b> 报告随批",
            "<b>ISO 9001 / 14001 / 45001</b>",
        ],
        buttons=[
            '<a class="btn btn-primary" href="contact.html#inquiryForm">获取 25Cr2Ni4MoV 报价 →</a>',
            '<a class="btn btn-ghost" href="insights/25cr2ni4mov-steel-guide.html">阅读材料说明</a>',
        ],
        crumb=[("首页", "./"), ("产品介绍", "products.html")],
        crumb_label="25Cr2Ni4MoV 锻件厂家",
        rfq_kicker="RFQ Checklist",
        rfq_title="25Cr2Ni4MoV 询价，准备这 4 项",
        rfq_items=[
            "图纸与尺寸：形状、尺寸公差、加工余量与取样位置要求",
            "技术条件：化学成分、力学性能、冶炼方式等验收要求",
            "数量与状态：件数、单重，调质态或正火加回火态",
            "检测要求：UT 标准与等级、取样位置、复验或疲劳试验要求",
        ],
        rfq_subject="25Cr2Ni4MoV 锻件报价",
        rfq_note="可按客户技术条件组织生产与复验，并在前期确认取样位置与验收条款。",
    )

    why = (
        '<section class="prod-band" id="why-grade">\n<div class="container">\n'
        + lead_section(
            "WHY 25Cr2Ni4MoV",
            "大截面、高应力旋转部件的用钢选择",
            "中碳 + 中铬 + 高镍 + 微钼钒的组合，针对的是大截面心部性能与强韧性匹配。",
        )
        + "\n"
        + app_grid([
            ("🏋️", "大截面心部性能", "Cr-Ni-Mo 组合提高淬透性，适合对心部性能有要求的大截面转子、轴类锻件。"),
            ("⚖️", "强度与韧性储备", "高镍含量带来更好的韧性与低温韧性；调质态通常可达 1000 MPa 级抗拉强度，实际以技术条件与检测结果为准。"),
            ("🔎", "面向旋转部件的质量控制", "冶炼方式、取样位置、疲劳指标、UT 标准与等级，可在技术评审阶段按项目逐项确认。"),
        ])
        + "\n</div>\n</section>"
    )

    grade_facts = (
        '<section class="lp-alt" id="grade-facts">\n<div class="container">\n'
        + lead_section(
            "GRADE FACTS",
            "先弄清：25Cr2Ni4MoV 不是 GB/T 3077 牌号",
            "买这个牌号，先要把“按什么标准、怎么写验收条款”说清楚。",
        )
        + '\n<div class="keynote">\n'
        + '<p>25Cr2Ni4MoV 不在 GB/T 3077 的牌号表里。它是汽轮机、飞轮储能等行业长期沿用的<strong>技术条件牌号</strong>，通常按行业技术条件或供需双方技术协议订货。采购时不要用近似国标牌号直接顶替——成分、冶炼、取样与验收条款都要写清。</p>\n'
        + '</div>\n'
        + '<h3 class="grade-sub">典型化学成分范围（行业资料参考，%）</h3>\n'
        + data_table(
            ["元素", "典型范围", "作用"],
            [
                ["C", "0.22–0.28", "强度基础"],
                ["Si", "0.15–0.35", "脱氧、辅助强化"],
                ["Mn", "0.30–0.60", "固溶强化、改善淬透性"],
                ["Cr", "1.20–1.70", "淬透性、回火稳定性"],
                ["Ni", "3.20–3.90", "韧性与低温性能（核心）"],
                ["Mo", "0.25–0.45", "抗回火脆性、淬透性"],
                ["V", "0.05–0.15", "细化晶粒、析出强化"],
            ],
        )
        + '\n<p class="grade-note">※ 上表为行业文献常见范围，仅供选材比对。判定请以实际炉批质保书对照订货技术条件原文，不同钢厂的企业标准窗口会有差异。</p>\n'
        + '<p class="lp-center-note"><a href="insights/25cr2ni4mov-steel-guide.html">查看完整《25Cr2Ni4MoV 是什么材料》 →</a> · <a href="insights/42crmo-vs-25cr2ni4mov.html">42CrMo 和 25Cr2Ni4MoV 怎么选 →</a></p>\n'
        + "</div>\n</section>"
    )

    scope = (
        '<section id="supply-scope">\n<div class="container">\n'
        + lead_section(
            "SUPPLY SCOPE",
            "供货范围、状态与随批文件",
            "按图纸和客户技术条件组织生产、热处理与检验。",
        )
        + "\n"
        + data_table(
            ["项目", "说明"],
            [
                ["锻件形态", "轴类 · 饼环类 · 转子类 · 异形锻件"],
                ["交货状态", "调质态 / 正火加回火态，按技术协议约定"],
                ["典型工艺路线", "钢锭 → 锻造 → 粗加工 → UT → 调质 → 性能与探伤复验 → 精加工"],
                ["适用方向", "汽轮机低压转子、飞轮储能转子等大截面高应力锻件"],
                ["随批文件", "化学成分、力学性能与 UT 超声波探伤报告"],
                ["取样与复验", "可按技术条件约定取样位置、验收指标与复验方式"],
            ],
        )
        + '\n<p class="grade-note">※ 上述工艺路线为典型安排，具体以图纸、技术条件和合同约定为准。</p>\n'
        + '<p class="lp-center-note"><a href="flywheel-rotor-forging-manufacturer.html">飞轮储能转子锻件厂家 →</a> · <a href="forgings.html">查看各类锻件 →</a></p>\n'
        + '<div class="product-gallery lp-gallery">\n'
        + '<div class="pg-item"><img alt="转子类锻件产品图" class="zoomable" data-zh-cap="转子类锻件产品图" loading="lazy" onclick="openLightbox(\'rotor-body.webp\',this)" src="rotor-body.webp"/></div>\n'
        + '<div class="pg-item"><img alt="直读光谱仪化学成分检测" class="zoomable" data-zh-cap="直读光谱仪化学成分检测" loading="lazy" onclick="openLightbox(\'equip-spectro.webp\',this)" src="equip-spectro.webp"/></div>\n'
        + '</div>\n<p class="lp-caption">左：转子类锻件产品图 · 右：直读光谱仪化学成分检测（点击可放大）</p>\n'
        + "</div>\n</section>"
    )

    buyer = (
        '<section class="lp-alt" id="acceptance">\n<div class="container">\n'
        + '<div class="buyer-notes">\n<h3>25Cr2Ni4MoV 采购与验收的 6 个要点</h3>\n<div class="bn-grid">\n'
        + '<div class="bn-item"><b>冶炼方式</b><span>真空脱气是这一级别的基本要求；关键件可约定电渣重熔（ESR）。</span></div>\n'
        + '<div class="bn-item"><b>取样位置</b><span>转子类性能样通常在 1/2 半径或近中心取样；表面试样代表不了心部。</span></div>\n'
        + '<div class="bn-item"><b>力学指标</b><span>写明抗拉强度、断面收缩率、冲击功等指标，必要时约定屈服强度与伸长率。</span></div>\n'
        + '<div class="bn-item"><b>疲劳要求</b><span>旋转部件不能只看拉伸与冲击，应约定疲劳极限或双方同意的疲劳验证方案。</span></div>\n'
        + '<div class="bn-item"><b>UT 探伤</b><span>写明标准（如 GB/T 6402、EN 10228-3）、验收等级，并在最终热处理后执行。</span></div>\n'
        + '<div class="bn-item"><b>可追溯性</b><span>要求炉号与质保书对应，每件可追溯；复验要求提前写入技术协议。</span></div>\n'
        + '</div>\n</div>\n</div>\n</section>'
    )

    faq_section = (
        '<section id="faq">\n<div class="container">\n'
        + lead_section("FAQ", "25Cr2Ni4MoV 锻件采购 · 常见问题")
        + "\n"
        + faq_html(faqs)
        + "\n</div>\n</section>"
    )

    related = (
        '<section class="lp-alt" id="related">\n<div class="container">\n'
        + lead_section("KEEP EXPLORING", "继续了解 25Cr2Ni4MoV")
        + "\n"
        + related_html([
            ("insights/25cr2ni4mov-steel-guide.html", "📘", "25Cr2Ni4MoV 是什么材料", "成分窗口、性能特点、交货形态与采购验收要点。", "阅读文章 →"),
            ("insights/42crmo-vs-25cr2ni4mov.html", "⚖️", "42CrMo 和 25Cr2Ni4MoV 怎么选", "从成分、淬透性、低温韧性与成本五个维度对比。", "阅读文章 →"),
            ("flywheel-rotor-forging-manufacturer.html", "⚡", "飞轮储能转子锻件厂家", "按图定制飞轮转子、转轴与配套盘件，10⁷ 周次疲劳验证。", "查看采购页 →"),
        ])
        + "\n</div>\n</section>"
    )

    cta = cta_section(
        "REQUEST A QUOTATION",
        "有 25Cr2Ni4MoV 锻件图纸或技术条件？",
        "发给我们，附上数量与验收要求。我们会确认可制造性、取样与检验方案，并给出供货与交期方案。",
        "获取 25Cr2Ni4MoV 报价 →",
        "发邮件询价 →",
        "25Cr2Ni4MoV 锻件报价",
        '电话：<a href="tel:17756343718">177 5634 3718</a>（微信同号） · <a href="tel:18930646778">189 3064 6778</a>（微信同号） · <a href="mailto:sales@lxshengda.com">sales@lxshengda.com</a>',
    )

    desc = "25Cr2Ni4MoV 锻件厂家：按图纸与技术条件定制轴类、饼环类、转子类及异形锻件，锻造 + 热处理 + 机械加工一体化，随批提供化学成分、力学性能与 UT 超声波探伤报告。"
    return dict(
        lang="zh",
        slug=slug,
        title="25Cr2Ni4MoV 锻件厂家｜转子 · 轴类 · 饼环锻件定制 | 郎溪胜达",
        desc=desc,
        keywords="25Cr2Ni4MoV,25Cr2Ni4MoV锻件,25Cr2Ni4MoV锻件厂家,25Cr2Ni4MoV轴类锻件,25Cr2Ni4MoV转子锻件,25Cr2Ni4MoV饼环锻件,高强韧性合金结构钢锻件,转子钢锻件",
        og_image="/rotor-body.webp",
        main_html=hero + why + grade_facts + scope + buyer + faq_section + related + cta,
        faqs=faqs,
        product_ld=product_ld,
        breadcrumb=breadcrumb,
    )


# =====================================================================
# 25Cr2Ni4MoV forgings — English
# =====================================================================
def crni_en():
    slug = "25cr2ni4mov-forgings.html"
    faqs = [
        (
            "Is 25Cr2Ni4MoV a GB/T 3077 grade?",
            "No. It is not listed in GB/T 3077. It is a technical-specification grade used in the steam turbine and flywheel energy storage industries, normally ordered against an industry specification or a buyer–supplier technical agreement.",
        ),
        (
            "Can 42CrMo or 40CrNiMoA replace 25Cr2Ni4MoV?",
            "Not as a simple substitution. 25Cr2Ni4MoV has higher nickel and a different level of hardenability, core toughness and low-temperature toughness. Any substitution requires an equal-strength, equal-toughness design review; downgrading a large-section, high-stress rotor is particularly risky.",
        ),
        (
            "What forging forms and delivery conditions do you offer?",
            "Shafts, discs and rings, rotor forgings and special-shape forgings. The delivery condition can be agreed as quenched and tempered or normalised and tempered.",
        ),
        (
            "What test documents are supplied with each lot?",
            "We can supply chemical composition, mechanical property and UT inspection reports to your technical conditions, and confirm sampling locations, acceptance properties and re-test arrangements during technical review.",
        ),
        (
            "How do I start a 25Cr2Ni4MoV forging RFQ?",
            "Send the drawing or rough-machined dimensions, technical conditions, quantity and piece weight, delivery condition, and the UT and property acceptance requirements. We will review manufacturability, sampling and the inspection plan, then quote.",
        ),
    ]
    breadcrumb = [
        ("Home", SITE + "/en/"),
        ("Products", SITE + "/en/products.html"),
        ("25Cr2Ni4MoV Forgings", SITE + "/en/" + slug),
    ]
    product_ld = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": "25Cr2Ni4MoV Forgings — Custom Rotor, Shaft, Disc and Ring Forgings",
        "alternateName": "25Cr2Ni4MoV rotor steel forgings / Cr-Ni-Mo-V high-strength alloy structural steel",
        "image": [SITE + "/rotor-body.webp", SITE + "/products-collage.webp"],
        "description": "Custom 25Cr2Ni4MoV rotor, shaft, disc, ring and special-shape forgings, produced to drawing and technical conditions with forging, heat treatment and machining, backed by chemical, mechanical and UT inspection reports.",
        "brand": {"@type": "Brand", "name": "Langxi Shengda Forging"},
        "manufacturer": {
            "@type": "Organization",
            "name": "Langxi Shengda Forging Co., Ltd.",
            "url": SITE + "/en/",
        },
        "material": "25Cr2Ni4MoV",
        "category": "Alloy structural steel forgings / Rotor, shaft and ring forgings",
    }
    hero = hero_html(
        "en", slug,
        tag="Cr-Ni-Mo-V rotor steel · Made to your technical conditions",
        h1='25Cr2Ni4MoV Forgings<br><span class="hl">for Rotors, Shafts, Discs &amp; Rings</span>',
        lead="25Cr2Ni4MoV is a high-strength Cr-Ni-Mo-V alloy structural steel for large-section, high-stress rotating parts. We forge, heat-treat and machine 25Cr2Ni4MoV shafts, discs, rings, rotor forgings and special-shape parts to your drawing and technical conditions.",
        chips=[
            "<b>Large-section</b> rotor steel",
            "<b>Shafts · Discs · Rings</b> built to drawing",
            "<b>Chemical · Mechanical · UT</b> reports",
            "<b>ISO 9001 / 14001 / 45001</b>",
        ],
        buttons=[
            '<a class="btn btn-primary" href="contact.html#inquiryForm">Request a 25Cr2Ni4MoV quote →</a>',
            '<a class="btn btn-ghost" href="forgings.html">Browse forging capabilities</a>',
        ],
        crumb=[("Home", "./"), ("Products", "products.html")],
        crumb_label="25Cr2Ni4MoV Forgings",
        rfq_kicker="RFQ Checklist",
        rfq_title="What to send for a 25Cr2Ni4MoV forging quotation",
        rfq_items=[
            "Drawing and dimensions: shape, tolerances, machining allowance and sampling requirements",
            "Technical conditions: chemical composition, mechanical properties and smelting route",
            "Quantity and condition: piece count, unit weight, quenched and tempered or normalised and tempered",
            "Inspection: UT standard and acceptance level, sampling position, re-test or fatigue requirements",
        ],
        rfq_subject="25Cr2Ni4MoV forging RFQ",
        rfq_note="Produced and re-tested to your technical conditions; sampling position and acceptance terms can be confirmed up front.",
    )

    why = (
        '<section class="prod-band" id="why-grade">\n<div class="container">\n'
        + lead_section(
            "WHY 25Cr2Ni4MoV",
            "A rotor steel for large sections and high-stress duty",
            "Medium carbon with chromium, about 3.5% nickel and micro-alloyed molybdenum and vanadium — designed for through-section performance where it matters.",
        )
        + "\n"
        + app_grid([
            ("🏋️", "Through-section hardenability", "The Cr-Ni-Mo combination gives 25Cr2Ni4MoV high hardenability, so large-section rotor and shaft forgings can develop uniform tempered properties from surface to core."),
            ("⚖️", "Strength with toughness reserve", "The low-carbon, high-nickel balance provides high strength with useful toughness, including low-temperature toughness. Actual properties follow the agreed technical conditions and test results."),
            ("🔎", "Quality controls for rotating parts", "Smelting route, sampling position, fatigue criteria and UT standard are reviewed project by project — the points that decide high-cycle fatigue consistency."),
        ])
        + "\n</div>\n</section>"
    )

    grade_facts = (
        '<section class="lp-alt" id="grade-facts">\n<div class="container">\n'
        + lead_section(
            "GRADE FACTS",
            "First, a grade fact: it is not a GB/T 3077 grade",
            "When buying this grade, start by agreeing which specification and acceptance clauses apply.",
        )
        + '\n<div class="keynote">\n'
        + '<p>25Cr2Ni4MoV is not listed in GB/T 3077. It is a <strong>technical-specification grade</strong> long used by the steam turbine and flywheel energy storage industries, normally ordered against an industry specification or a buyer–supplier technical agreement. Do not substitute a similar GB/T 3077 grade directly: composition, smelting, sampling and acceptance terms should all be written down.</p>\n'
        + '</div>\n'
        + '<h3 class="grade-sub">Typical chemical composition window (industry reference, %)</h3>\n'
        + data_table(
            ["Element", "Typical range", "Role"],
            [
                ["C", "0.22–0.28", "Strength base"],
                ["Si", "0.15–0.35", "Deoxidation; secondary strengthening"],
                ["Mn", "0.30–0.60", "Solid-solution strengthening; hardenability"],
                ["Cr", "1.20–1.70", "Hardenability; tempering stability"],
                ["Ni", "3.20–3.90", "Toughness and low-temperature performance (key)"],
                ["Mo", "0.25–0.45", "Resistance to temper embrittlement; hardenability"],
                ["V", "0.05–0.15", "Grain refinement; precipitation strengthening"],
            ],
        )
        + '\n<p class="grade-note">※ Typical ranges from industry literature, for grade comparison only. Actual composition is governed by the technical agreement and the mill certificate; company standard windows may vary.</p>\n'
        + '<p class="lp-center-note"><a href="flywheel-rotor-forging-manufacturer.html">See flywheel rotor forging solutions →</a> · <a href="insights/forging-ratio-and-internal-quality.html">Read: forging ratio and internal quality →</a></p>\n'
        + "</div>\n</section>"
    )

    scope = (
        '<section id="supply-scope">\n<div class="container">\n'
        + lead_section(
            "SUPPLY SCOPE",
            "Forging forms, delivery condition and batch documents",
            "Production, heat treatment and inspection are organised to your drawing and technical conditions.",
        )
        + "\n"
        + data_table(
            ["Item", "What Shengda supplies"],
            [
                ["Forging forms", "Shafts · Discs and rings · Rotor forgings · Special-shape forgings"],
                ["Delivery condition", "Quenched and tempered, or normalised and tempered — as agreed in the technical agreement"],
                ["Typical process route", "Steel ingot → forging → rough machining → UT → quench-and-temper → property and UT re-check → finish machining"],
                ["Typical applications", "Steam turbine low-pressure rotors · flywheel energy storage rotors · other large-section, high-stress rotating parts"],
                ["Sampling and re-test", "Sampling position, acceptance properties and re-test method agreed to your technical conditions"],
                ["Dispatch documents", "Chemical composition, mechanical property and UT inspection reports"],
            ],
        )
        + '\n<p class="grade-note">※ The route above is typical; final requirements follow the drawing, technical conditions and contract.</p>\n'
        + '<p class="lp-center-note"><a href="flywheel-rotor-forging-manufacturer.html">Flywheel rotor forging manufacturer →</a> · <a href="forgings.html">Forging capabilities →</a></p>\n'
        + '<div class="product-gallery lp-gallery">\n'
        + '<div class="pg-item"><img alt="Rotor-type forging product view" class="zoomable" data-en-cap="Rotor-type forging product view" loading="lazy" onclick="openLightbox(\'../rotor-body.webp\',this)" src="../rotor-body.webp"/></div>\n'
        + '<div class="pg-item"><img alt="Optical emission spectrometer for chemical composition analysis" class="zoomable" data-en-cap="Optical emission spectrometer for chemical composition analysis" loading="lazy" onclick="openLightbox(\'../equip-spectro.webp\',this)" src="../equip-spectro.webp"/></div>\n'
        + '</div>\n<p class="lp-caption">Left: rotor-type forging product view · Right: optical emission spectrometer for chemical analysis (click to enlarge)</p>\n'
        + "</div>\n</section>"
    )

    buyer = (
        '<section class="lp-alt" id="acceptance">\n<div class="container">\n'
        + '<div class="buyer-notes">\n<h3>Six points to fix in your 25Cr2Ni4MoV RFQ</h3>\n<div class="bn-grid">\n'
        + '<div class="bn-item"><b>Smelting route</b><span>Vacuum degassing is the usual baseline for this class; ESR can be specified for critical parts.</span></div>\n'
        + '<div class="bn-item"><b>Sampling position</b><span>Rotor properties are commonly sampled at 1/2 radius or near centre; a surface sample does not represent the core.</span></div>\n'
        + '<div class="bn-item"><b>Mechanical properties</b><span>State tensile strength, reduction of area and impact energy — and yield strength or elongation where required.</span></div>\n'
        + '<div class="bn-item"><b>Fatigue requirements</b><span>For rotating parts, agree a fatigue limit or a fatigue verification protocol; tensile and impact tests alone are not enough.</span></div>\n'
        + '<div class="bn-item"><b>UT inspection</b><span>Name the standard (e.g. GB/T 6402, EN 10228-3) and acceptance level, and require inspection after final heat treatment.</span></div>\n'
        + '<div class="bn-item"><b>Traceability</b><span>Require the heat number on the mill certificate and one-to-one traceability back to each part.</span></div>\n'
        + '</div>\n</div>\n</div>\n</section>'
    )

    faq_section = (
        '<section id="faq">\n<div class="container">\n'
        + lead_section("FAQ", "25Cr2Ni4MoV forgings — purchasing FAQ")
        + "\n"
        + faq_html(faqs)
        + "\n</div>\n</section>"
    )

    related = (
        '<section class="lp-alt" id="related">\n<div class="container">\n'
        + lead_section("KEEP EXPLORING", "More on rotor steels and forging quality")
        + "\n"
        + related_html([
            ("flywheel-rotor-forging-manufacturer.html", "⚡", "Flywheel Rotor Forging Manufacturer", "Custom flywheel rotors, rotor shafts and matching discs with 10⁷-cycle fatigue verification.", "View the page →"),
            ("insights/forging-ratio-and-internal-quality.html", "📄", "Forging ratio and internal quality", "What a reduction ratio does — and does not — guarantee for the core.", "Read the guide →"),
            ("insights/ut-acceptance-criteria-forgings.html", "🔎", "UT acceptance criteria for forgings", "How to specify the UT standard, acceptance level and inspection timing.", "Read the guide →"),
        ])
        + "\n</div>\n</section>"
    )

    cta = cta_section(
        "REQUEST A QUOTATION",
        "Have a 25Cr2Ni4MoV drawing or technical specification?",
        "Send it with the quantity and acceptance requirements. We will review manufacturability, sampling and the inspection plan, and propose supply and delivery.",
        "Request a 25Cr2Ni4MoV quote →",
        "Email your RFQ →",
        "25Cr2Ni4MoV forging RFQ",
        'Phone / WeChat: <a href="tel:+8617756343718">+86 177 5634 3718</a> · <a href="tel:+8618930646778">+86 189 3064 6778</a> · <a href="mailto:sales@lxshengda.com">sales@lxshengda.com</a>',
    )

    desc = "Custom 25Cr2Ni4MoV forgings for rotors, shafts, discs and rings. Make-to-drawing forging, heat treatment and machining with chemical, mechanical and UT reports."
    return dict(
        lang="en",
        slug=slug,
        title="25Cr2Ni4MoV Forgings | Rotor, Shaft & Ring Supplier | Shengda",
        desc=desc,
        keywords="25Cr2Ni4MoV, 25Cr2Ni4MoV forgings, 25Cr2Ni4MoV forging supplier, 25Cr2Ni4MoV rotor forging, 25Cr2Ni4MoV shaft forging, rotor steel forgings, high strength alloy steel forgings",
        og_image="/rotor-body.webp",
        main_html=hero + why + grade_facts + scope + buyer + faq_section + related + cta,
        faqs=faqs,
        product_ld=product_ld,
        breadcrumb=breadcrumb,
    )


# =====================================================================
# 写入、站内入口与 sitemap / llms 更新
# =====================================================================
def write_text(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def write_pages():
    builders = [h13_zh, h13_en, flywheel_zh, flywheel_en, crni_zh, crni_en]
    for fn in builders:
        d = fn()
        out = HERE / ("en" if d["lang"] == "en" else "") / d["slug"]
        page = render_document(**d)
        src = SOURCE_BY_SLUG.get(d["slug"], "")
        if src:
            page = page.replace(
                'href="contact.html#inquiryForm"',
                f'href="contact.html?src={src}#inquiryForm"',
            )
        # 直点 mailto 的访客也得到一份结构化邮件草稿，并带上采购页地址。
        topic_en, topic_zh = MAIL_TOPIC_BY_SLUG.get(d["slug"], ("forgings", "锻件"))
        page_url = SITE + ("/en/" if d["lang"] == "en" else "/") + d["slug"]
        if d["lang"] == "en":
            mail_body = (
                "Hello Shengda team,\n\nPlease quote the following:\n"
                f"- Product / grade: {topic_en}\n"
                "- Drawing or size (diameter / dimensions):\n"
                "- Quantity:\n"
                "- Required delivery date:\n"
                "- Inspection / documentation requirements:\n\n"
                f"Sent from: {page_url}"
            )
        else:
            mail_body = (
                "胜达团队，您好！\n\n请协助报价：\n"
                f"- 产品 / 牌号：{topic_zh}\n"
                "- 图纸或规格（直径 / 尺寸）：\n"
                "- 数量：\n"
                "- 期望到货时间：\n"
                "- 检验 / 文件要求：\n\n"
                f"来自采购页：{page_url}"
            )
        encoded_body = quote(mail_body, safe="")
        page = re.sub(
            r'href="(mailto:[^"\s]*\?subject=[^"]*)"',
            lambda m: m.group(0) if "&body=" in m.group(0) else f'href="{m.group(1)}&body={encoded_body}"',
            page,
        )
        write_text(out, page)
        print("written", out.relative_to(HERE))


def update_sitemap_xml():
    pairs = [
        ("sitemap.xml", [
            SITE + "/h13-die-steel-supplier.html",
            SITE + "/flywheel-rotor-forging-manufacturer.html",
            SITE + "/25cr2ni4mov-forgings.html",
        ]),
        ("sitemap_en.xml", [
            SITE + "/en/h13-die-steel-supplier.html",
            SITE + "/en/flywheel-rotor-forging-manufacturer.html",
            SITE + "/en/25cr2ni4mov-forgings.html",
        ]),
    ]
    for filename, urls in pairs:
        path = HERE / filename
        text = path.read_text(encoding="utf-8")
        new_blocks = []
        for url in urls:
            if f"<loc>{url}</loc>" in text:
                continue
            new_blocks.append(
                "  <url>\n"
                f"    <loc>{url}</loc>\n"
                f"    <lastmod>{TODAY}</lastmod>\n"
                "    <changefreq>monthly</changefreq>\n"
                "    <priority>0.9</priority>\n"
                "  </url>\n"
            )
        if new_blocks:
            block = "".join(new_blocks)
            text = text.replace("</urlset>", block + "</urlset>", 1)
            write_text(path, text)
            print("sitemap updated:", filename, len(new_blocks), "new urls")
        else:
            print("sitemap already has urls:", filename)


GUIDES = [
    {
        "slug": "h13-die-steel-supplier.html",
        "icon": "🛠️",
        "zh_title": "H13 模具钢供应商",
        "en_title": "H13 Die Steel Supplier",
        "zh_desc": "宝钢 H13 圆钢、锻件与热处理件：供货形态、检验范围与询价要点。",
        "en_desc": "Baosteel H13 bars, forged blocks and heat-treated parts: supply forms, inspection scope and RFQ checklist.",
        "zh_more": "查看采购页 →",
        "en_more": "View procurement page →",
    },
    {
        "slug": "flywheel-rotor-forging-manufacturer.html",
        "icon": "⚡",
        "zh_title": "飞轮储能转子锻件厂家",
        "en_title": "Flywheel Rotor Forging Manufacturer",
        "zh_desc": "按图定制转子、转轴与配套盘件，10⁷ 周次高周疲劳验证与全流程 UT。",
        "en_desc": "Custom rotors, shafts and discs with 10⁷-cycle fatigue verification and full-process UT.",
        "zh_more": "查看采购页 →",
        "en_more": "View procurement page →",
    },
    {
        "slug": "25cr2ni4mov-forgings.html",
        "icon": "🔩",
        "zh_title": "25Cr2Ni4MoV 锻件厂家",
        "en_title": "25Cr2Ni4MoV Forgings",
        "zh_desc": "转子、轴类、饼环类锻件定制：成分窗口、供货范围与验收要点。",
        "en_desc": "Rotor, shaft, disc and ring forgings: composition window, supply scope and acceptance points.",
        "zh_more": "查看采购页 →",
        "en_more": "View procurement page →",
    },
]


def guide_cards_html(lang):
    cards = []
    for g in GUIDES:
        t_attr = html.escape(g["zh_title"], quote=True)
        et_attr = html.escape(g["en_title"], quote=True)
        d_attr = html.escape(g["zh_desc"], quote=True)
        ed_attr = html.escape(g["en_desc"], quote=True)
        m_attr = html.escape(g["zh_more"], quote=True)
        em_attr = html.escape(g["en_more"], quote=True)
        title = g["zh_title"] if lang == "zh" else g["en_title"]
        desc = g["zh_desc"] if lang == "zh" else g["en_desc"]
        more = g["zh_more"] if lang == "zh" else g["en_more"]
        cards.append(
            '<div class="portal-card">\n'
            f'<div class="pc-ic">{g["icon"]}</div>\n'
            f'<h3 data-en="{et_attr}" data-zh="{t_attr}">{title}</h3>\n'
            f'<p data-en="{ed_attr}" data-zh="{d_attr}">{desc}</p>\n'
            f'<a data-en="{em_attr}" data-zh="{m_attr}" href="{g["slug"]}">{more}</a>\n'
            '</div>\n'
        )
    return "".join(cards)


def update_sitemap_pages():
    for lang, rel in (("zh", "sitemap.html"), ("en", "en/sitemap.html")):
        path = HERE / rel
        text = path.read_text(encoding="utf-8")
        start = "<!-- lp:guides:start -->"
        end = "<!-- lp:guides:end -->"
        block = start + "\n" + guide_cards_html(lang) + end + "\n"
        if start in text:
            text = re.sub(re.escape(start) + ".*?" + re.escape(end) + r"\n?", block, text, flags=re.S)
        else:
            tech_idx = text.index('<h3 data-en="Technical Notes"')
            card_idx = text.rfind('<div class="portal-card">', 0, tech_idx)
            text = text[:card_idx] + block + text[card_idx:]

        # 新增页面尚未被 Bing 核实收录，同步修正“全站都已收录”的绝对表述。
        zh_seo = (
            "此前上线的页面均已通过公开搜索逐页核实，被 Bing 收录。网站地图与 IndexNow 推送让中英两个版本在搜索引擎中保持同步；"
            "中英同名页面之间设置了双向 hreflang 标注与正文互链，向搜索引擎标明二者是同一内容的语言版本，避免其中一版被误判为重复内容而丢弃。"
            "新增的采购页也会随站点地图提交，并持续复查收录情况。"
        )
        en_seo = (
            "All previously published pages have been verified as indexed by Bing through public search. Sitemaps and IndexNow submissions "
            "keep both language versions in sync with search engines. Matching Chinese and English pages carry reciprocal hreflang tags "
            "and in-content language links, telling search engines they are language versions of the same content — so neither version "
            "is mistaken for a duplicate and dropped. Newly added procurement pages are submitted with the sitemaps and will be rechecked "
            "as they are indexed."
        )
        visible = zh_seo if lang == "zh" else en_seo
        p_html = (
            '<p data-en="' + html.escape(en_seo, quote=True) + '" data-zh="' + html.escape(zh_seo, quote=True) + '">'
            + visible + "</p>"
        )
        m = re.search(r'<div class="seo-card">.*?</div>', text, flags=re.S)
        if m:
            old_block = m.group(0)
            new_block = re.sub(r"<p\b[^>]*>.*?</p>", lambda _: p_html, old_block, count=1, flags=re.S)
            text = text.replace(old_block, new_block, 1)
        write_text(path, text)
        print("sitemap page updated:", rel)


def update_llms():
    path = HERE / "llms.txt"
    text = path.read_text(encoding="utf-8")
    en_marker = "## Procurement guides (English)"
    en_block = (
        "## Procurement guides (English)\n\n"
        "- [H13 Die Steel Supplier](https://www.lxshengda.com/en/h13-die-steel-supplier.html): Baosteel H13 round bars, forged blocks and heat-treated parts — supply forms, inspection scope and RFQ checklist\n"
        "- [Flywheel Rotor Forging Manufacturer](https://www.lxshengda.com/en/flywheel-rotor-forging-manufacturer.html): custom energy-storage rotors, rotor shafts and discs — 10⁷-cycle fatigue verification and full-process UT\n"
        "- [25Cr2Ni4MoV Forgings](https://www.lxshengda.com/en/25cr2ni4mov-forgings.html): rotor, shaft, disc and ring forgings to technical conditions — composition window and acceptance checklist\n\n"
    )
    if en_marker not in text:
        anchor = "## Technical notes (English)"
        text = text.replace(anchor, en_block + anchor, 1)
    zh_marker = "## 中文采购指南（Chinese）"
    if zh_marker not in text:
        zh_block = (
            "\n\n## 中文采购指南（Chinese）\n\n"
            "- [H13 模具钢供应商](https://www.lxshengda.com/h13-die-steel-supplier.html)：宝钢 H13 圆钢、锻件与热处理件的供货形态、检验范围与询价要点\n"
            "- [飞轮储能转子锻件厂家](https://www.lxshengda.com/flywheel-rotor-forging-manufacturer.html)：按图定制转子、转轴及配套盘件，10⁷ 周次高周疲劳验证与全流程 UT\n"
            "- [25Cr2Ni4MoV 锻件厂家](https://www.lxshengda.com/25cr2ni4mov-forgings.html)：轴类、饼环类、转子类锻件，成分窗口与采购验收要点\n"
        )
        text = text.rstrip() + zh_block
    write_text(path, text)
    print("llms.txt updated")


def insert_bridge(rel, bridge):
    path = HERE / rel
    text = path.read_text(encoding="utf-8")
    # 已有页面沿用全站既有的 .xlink-note 提示条样式，不额外加载 landing.css。
    bridge = bridge.replace('<p class="lp-bridge">', '<p class="xlink-note" style="margin-top:14px" data-lp="bridge">')
    if 'data-lp="bridge"' in text:
        print("bridge already present:", rel)
        return
    if '<p class="lp-bridge">' in text:
        text = text.replace('<p class="lp-bridge">', '<p class="xlink-note" style="margin-top:14px" data-lp="bridge">')
        write_text(path, text)
        print("bridge style migrated:", rel)
        return
    idx = text.index('<div class="pdetail-media">')
    close_idx = text.rfind("</div>", 0, idx)
    text = text[:close_idx] + "\n" + bridge + "\n" + text[close_idx:]
    write_text(path, text)
    print("bridge inserted:", rel)


def patch_existing_pages():
    h13_en_visible = (
        '<p class="lp-bridge"><a data-en="Buying for production? Open the H13 die steel supplier page — supply forms, inspection &amp; RFQ checklist →" '
        'data-zh="采购询价：打开 H13 模具钢供应商采购页 — 供货形态、检验范围与询价要点 →" href="h13-die-steel-supplier.html">'
        'Buying for production? Open the H13 die steel supplier page — supply forms, inspection &amp; RFQ checklist →</a></p>'
    )
    h13_zh_visible = (
        '<p class="lp-bridge"><a data-en="Buying for production? Open the H13 die steel supplier page — supply forms, inspection &amp; RFQ checklist →" '
        'data-zh="采购询价：打开 H13 模具钢供应商采购页 — 供货形态、检验范围与询价要点 →" href="h13-die-steel-supplier.html">'
        '采购询价：打开 H13 模具钢供应商采购页 — 供货形态、检验范围与询价要点 →</a></p>'
    )
    fly_en_visible = (
        '<p class="lp-bridge">'
        '<a data-en="Procurement guide: flywheel rotor forging manufacturer — custom to drawing, fatigue verification &amp; RFQ checklist →" '
        'data-zh="采购视角：飞轮储能转子锻件厂家 — 按图定制、疲劳验证与询价要点 →" href="flywheel-rotor-forging-manufacturer.html">'
        'Procurement guide: flywheel rotor forging manufacturer — custom to drawing, fatigue verification &amp; RFQ checklist →</a>'
        ' 　·　'
        '<a data-en="25Cr2Ni4MoV forgings →" data-zh="25Cr2Ni4MoV 锻件 →" href="25cr2ni4mov-forgings.html">25Cr2Ni4MoV forgings →</a>'
        '</p>'
    )
    fly_zh_visible = (
        '<p class="lp-bridge">'
        '<a data-en="Procurement guide: flywheel rotor forging manufacturer — custom to drawing, fatigue verification &amp; RFQ checklist →" '
        'data-zh="采购视角：飞轮储能转子锻件厂家 — 按图定制、疲劳验证与询价要点 →" href="flywheel-rotor-forging-manufacturer.html">'
        '采购视角：飞轮储能转子锻件厂家 — 按图定制、疲劳验证与询价要点 →</a>'
        '　·　'
        '<a data-en="25Cr2Ni4MoV forgings →" data-zh="25Cr2Ni4MoV 锻件 →" href="25cr2ni4mov-forgings.html">25Cr2Ni4MoV 锻件 →</a>'
        '</p>'
    )
    insert_bridge("h13.html", h13_zh_visible)
    insert_bridge("en/h13.html", h13_en_visible)
    insert_bridge("flywheel-rotor.html", fly_zh_visible)
    insert_bridge("en/flywheel-rotor.html", fly_en_visible)


# 文章 → 采购页的正文内链（放在文章末尾的 .art-cta 里，是编辑性入口，
# 不是全站模板链接，权重比页脚/站点地图更集中）。重跑本脚本会幂等补回。
ARTICLE_INBOUND_LINKS = {
    "insights/h13-1-2344-skd61-difference.html": (
        "../h13-die-steel-supplier.html",
        "H13 模具钢供应商采购页 — 供货形态、检验范围与询价清单 →",
        "采购入口：",
    ),
    "insights/hot-forging-die-steel-selection.html": (
        "../h13-die-steel-supplier.html",
        "H13 模具钢供应商采购页 — 宝钢渠道、检验项目与询价要点 →",
        "采购入口：",
    ),
    "insights/flywheel-rotor-forged-vs-cast.html": (
        "../flywheel-rotor-forging-manufacturer.html",
        "飞轮储能转子锻件厂家采购页 — 10⁷ 周次疲劳验证、全流程 UT 与询价清单 →",
        "采购入口：",
    ),
    "insights/flywheel-rotor-forging-specification.html": (
        "../flywheel-rotor-forging-manufacturer.html",
        "飞轮储能转子锻件厂家采购页 — 按图定制、供货范围与询价清单 →",
        "采购入口：",
    ),
    "insights/25cr2ni4mov-steel-guide.html": (
        "../25cr2ni4mov-forgings.html",
        "25Cr2Ni4MoV 锻件厂家采购页 — 供货形态、成分窗口与采购验收要点 →",
        "采购入口：",
    ),
    "insights/42crmo-vs-25cr2ni4mov.html": (
        "../25cr2ni4mov-forgings.html",
        "25Cr2Ni4MoV 锻件厂家采购页 — 按图定制与询价验收清单 →",
        "采购入口：",
    ),
    "en/insights/h13-vs-1-2344-vs-skd61.html": (
        "../h13-die-steel-supplier.html",
        "H13 die steel supplier page — supply forms, inspection scope and RFQ checklist →",
        "Procurement page:",
    ),
    "en/insights/5crnimo-vs-5crni2mov-vs-h13.html": (
        "../h13-die-steel-supplier.html",
        "H13 die steel supplier page — round bars, forged blocks, heat-treated parts and RFQ checklist →",
        "Procurement page:",
    ),
    "en/insights/forged-vs-cast-flywheel-rotor.html": (
        "../flywheel-rotor-forging-manufacturer.html",
        "Flywheel rotor forging manufacturer — supply scope, 10⁷-cycle fatigue verification and RFQ checklist →",
        "Procurement page:",
    ),
    "en/insights/forging-ratio-and-internal-quality.html": (
        "../25cr2ni4mov-forgings.html",
        "25Cr2Ni4MoV forgings — rotor steel supply, composition window and RFQ acceptance points →",
        "Procurement page:",
    ),
}


def patch_article_inbound_links():
    for rel, (href, anchor, label) in ARTICLE_INBOUND_LINKS.items():
        path = HERE / rel
        text = path.read_text(encoding="utf-8")
        if 'data-lp-inbound="1"' in text:
            continue
        m = re.search(r'<div class="art-cta">.*?</div>', text, re.S)
        if not m:
            print("art-cta not found:", rel)
            continue
        block = m.group(0)
        bridge = (
            f'<p data-lp-inbound="1" style="margin:-2px 0 0;font-size:13px">'
            f'<span style="color:#E8590C;font-weight:700">{label}</span> '
            f'<a href="{href}" style="color:#1B4F9C;font-weight:600">{anchor}</a></p>'
        )
        new_block = block[:-6] + bridge + "</div>"
        text = text.replace(block, new_block, 1)
        write_text(path, text)
        print("article inbound link added:", rel)


def patch_products_page_links():
    """从产品总览的高流量产品卡再补 3 个采购页入口（中英各 3 个）。"""
    plan = {
        "products.html": [
            ("h13.html", "../", "h13-die-steel-supplier.html", "H13 模具钢供应商采购页 →", "H13 steel supplier page →"),
            ("flywheel-rotor.html", "../", "flywheel-rotor-forging-manufacturer.html", "飞轮储能转子锻件厂家采购页 →", "Flywheel rotor forging manufacturer page →"),
            ("forgings.html", "../", "25cr2ni4mov-forgings.html", "25Cr2Ni4MoV 锻件 →", "25Cr2Ni4MoV forgings →"),
        ],
        "en/products.html": [
            ("h13.html", "../", "h13-die-steel-supplier.html", "H13 模具钢供应商采购页 →", "H13 steel supplier page →"),
            ("flywheel-rotor.html", "../", "flywheel-rotor-forging-manufacturer.html", "飞轮储能转子锻件厂家采购页 →", "Flywheel rotor forging manufacturer page →"),
            ("forgings.html", "../", "25cr2ni4mov-forgings.html", "25Cr2Ni4MoV 锻件 →", "25Cr2Ni4MoV forgings →"),
        ],
    }
    for rel, entries in plan.items():
        path = HERE / rel
        text = path.read_text(encoding="utf-8")
        if "data-lp-product" in text:
            continue
        is_en = rel.startswith("en/")
        for source_href, _prefix, target, zh_label, en_label in entries:
            # 产品页目录层级不同：根目录页面用相对根链接，en/ 页面同目录。
            target_href = target if is_en else target
            pat = re.compile(
                r'<div class="p-more"><a[^>]*href="' + re.escape(source_href) + r'">[^<]*</a></div>'
            )
            m = pat.search(text)
            if not m:
                print("product p-more not found:", rel, source_href)
                continue
            old_block = m.group(0)
            visible = en_label if is_en else zh_label
            extra = (
                '　·　<a data-lp-product="1" '
                f'data-en="{html.escape(en_label, quote=True)}" data-zh="{html.escape(zh_label, quote=True)}" '
                f'href="{target_href}">{visible}</a>'
            )
            new_block = old_block[:-6] + extra + "</div>"
            text = text.replace(old_block, new_block, 1)
        write_text(path, text)
        print("products page procurement links added:", rel)


def main():
    write_pages()
    update_sitemap_xml()
    update_sitemap_pages()
    update_llms()
    patch_existing_pages()
    patch_article_inbound_links()
    patch_products_page_links()
    # 让全站已有的 style.css / main.js / landing.css / tracking.js 引用
    # 都带上当前内容哈希版本，避免 24h 浏览器缓存继续用旧脚本。
    import bump_assets
    bump_assets.bump(verbose=False)


if __name__ == "__main__":
    main()
