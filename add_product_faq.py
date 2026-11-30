# -*- coding: utf-8 -*-
"""给缺少 FAQ 的产品页补 FAQPage JSON-LD + 可见 FAQ 区块（幂等）"""
import io, os

# slug -> (FAQ标题zh, FAQ标题en, [(问zh,问en,答zh,答en), ...])
DATA = {
 "cylinder-barrel.html": (
  "油缸筒体 · 常见问题", "Hydraulic Cylinder Barrels — FAQ", [
   ("油缸筒体常用哪些材质？",
    "Which grades are common for cylinder barrels?",
    "常用 27SiMn、35CrMo、42CrMo，按压力等级与耐磨要求选用；大口径或高载荷工况可做调质或表面处理。",
    "Common grades are 27SiMn, 35CrMo and 42CrMo, selected by pressure class and wear demand; quenching and tempering or surface treatment is available for large-bore or high-load service."),
   ("筒体是锻件还是无缝钢管？",
    "Are the barrels forged or seamless tube?",
    "大口径、厚壁及高要求筒体采用锻造成型，组织致密、无焊缝，壁厚均匀性优于焊接管；常规小口径可用无缝管。",
    "Large-bore, thick-wall and high-duty barrels are forged — dense structure, no weld seam and better wall uniformity than welded tube; standard small bores can use seamless pipe."),
   ("筒体交付前做哪些检验？",
    "What inspections are done before delivery?",
    "提供化学成分、力学性能（调质后）、尺寸与直线度检测，并可配套 UT 超声波探伤，检测报告随货。",
    "Chemical composition, mechanical properties (after Q&T), dimensions and straightness are checked, with UT inspection available on request and reports supplied with the goods."),
   ("能否按图纸定制内孔与长度？",
    "Can bore and length be made to drawings?",
    "可以。按图纸或样品定制内径、外径、长度与端面形式，支持粗加工、调质态及珩磨态交付。",
    "Yes. Bore, outer diameter, length and end form are made to drawing or sample, with rough-machined, quenched-and-tempered or honed delivery conditions."),
  ]),
 "forgings.html": (
  "各类锻件 · 常见问题", "Custom Forgings — FAQ", [
   ("可以按图纸定制非标锻件吗？",
    "Do you make custom forgings to drawing?",
    "可以。支持来图、来样定制轴类、环形、饼类、模块等非标锻件，覆盖 42CrMo、4140、40Cr、35CrMo、45# 等常用牌号。",
    "Yes. We make custom shafts, rings, discs and blocks to drawing or sample, covering 42CrMo, 4140, 40Cr, 35CrMo, 45# and other common grades."),
   ("自由锻和模锻怎么选？",
    "Open-die or closed-die forging — which to choose?",
    "单件小批、大尺寸或外形简单件多用自由锻；批量大、形状复杂且尺寸一致性要求高时选模锻。我们两种工艺都支持。",
    "Open-die forging suits small batches, large sizes and simple shapes; closed-die forging fits high volumes with complex shapes and tight consistency. We support both."),
   ("锻件交货状态有哪些？",
    "What delivery conditions are available?",
    "常见为毛坯、粗车（光坯）、调质或正火态交货，可按后续加工与使用要求约定热处理状态和硬度区间。",
    "Common conditions are as-forged, rough-turned (blank), quenched-and-tempered or normalized; heat-treatment state and hardness range can be agreed to suit downstream machining and service."),
   ("内部质量如何保证？",
    "How is internal quality assured?",
    "通过锻造比控制、合理的锻造与热处理工艺保证组织致密，并可配套 UT 超声波探伤与力学性能检测，报告随货。",
    "Dense structure is ensured through forging-ratio control and proper forging/heat-treatment practice, with UT inspection and mechanical testing available and reports supplied."),
  ]),
 "stainless-forging.html": (
  "不锈钢锻件 · 常见问题", "Stainless Steel Forgings — FAQ", [
   ("不锈钢锻件常用哪些牌号？",
    "Which grades are common for stainless forgings?",
    "马氏体不锈钢常用 2Cr13（相当于 AISI 420 / 1.4021），兼顾强度与耐蚀，适配轴类、泵阀与化工部件；其他牌号可按需探讨。",
    "Martensitic grade 2Cr13 (≈ AISI 420 / 1.4021) is common, balancing strength and corrosion resistance for shafts, pump/valve and chemical parts; other grades can be discussed."),
   ("2Cr13 锻后如何热处理？",
    "How is 2Cr13 heat-treated after forging?",
    "通常采用退火软化便于加工，最终按需调质获得所需强度与韧性；锻后及时退火有助于控制组织与硬度。",
    "It is usually annealed to soften for machining, then quenched and tempered as needed for the required strength and toughness; prompt post-forge annealing helps control structure and hardness."),
   ("不锈钢锻件如何保证耐蚀性？",
    "How is corrosion resistance ensured?",
    "通过成分控制、固溶/调质热处理与表面质量管控保证耐蚀性能，并可提供化学成分与力学性能检测报告。",
    "Corrosion resistance is ensured through composition control, solution/Q&T heat treatment and surface-quality management, with chemical and mechanical test reports available."),
   ("能否定制非标不锈钢轴与环？",
    "Can non-standard stainless shafts and rings be made?",
    "可以。按图纸定制轴、环、法兰等，支持锻造 + 热处理 + 精密加工一体化，检测报告随货交付。",
    "Yes. Shafts, rings and flanges are made to drawing, with integrated forging, heat treatment and precision machining, and inspection reports supplied with the goods."),
  ]),
}

def esc(s):
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', ' ')

for fn, (title_zh, title_en, qas) in DATA.items():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), fn)
    s = io.open(p, encoding='utf-8').read()
    if 'data-faq-injected="1"' in s:
        print('跳过（已注入）:', fn); continue

    # ---------- JSON-LD FAQPage ----------
    qs = []
    for qzh, qen, azh, aen in qas:
        name_zh = '<span data-en="%s" data-zh="%s">%s</span>' % (esc(qen), esc(qzh), qzh)
        ans_zh = '<p data-en="%s" data-zh="%s">%s</p>' % (esc(aen), esc(azh), azh)
        qs.append('''<details class="faq-item">
<summary>%s</summary>
<div class="a-body">%s</div>
</details>''' % (name_zh, ans_zh))
    faq_html = '''
<section class="faq-band" data-faq-injected="1">
<div class="container">
<div class="sec-head">
<div class="en">FAQ</div>
<h2 data-en="%s" data-zh="%s">%s</h2>
</div>
<div class="faq-list">
%s
</div>
</div>
</section>
''' % (esc(title_en), esc(title_zh), title_zh, '\n'.join(qs))

    # JSON-LD 用中文文案（build_en 会用 data-zh/data-en 配对自动英文化；这里 FAQ 的 data 在可见区块）
    ld_items = []
    for qzh, qen, azh, aen in qas:
        ld_items.append('''    {
      "@type": "Question",
      "name": "%s",
      "acceptedAnswer": {"@type": "Answer", "text": "%s"}
    }''' % (esc(qzh), esc(azh)))
    ld = '''<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
%s
  ]
}
</script>
''' % (',\n'.join(ld_items))

    # 插到最后一个 </script>（JSON-LD 区）之后 —— 用 </head> 前更安全
    assert '</head>' in s, fn
    s = s.replace('</head>', ld + '</head>', 1)
    # 可见区块插到 footer 前
    assert '<footer class="site-footer">' in s, fn
    s = s.replace('<footer class="site-footer">', faq_html + '<footer class="site-footer">', 1)
    io.open(p, 'w', encoding='utf-8', newline='').write(s)
    print('已注入:', fn, '(%d Q&A)' % len(qas))
