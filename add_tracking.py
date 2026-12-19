"""幂等注入统计脚本引用：所有 HTML 页 + 4 个生成器 head 模板。
引用统一用根绝对路径 /tracking.js，账号 ID 集中在 tracking.js 里管理。"""
import io, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
TAG = '<script async src="/tracking.js"></script>'

# 1) 现有 HTML 页（排除备份目录）
htmls = []
for root, dirs, files in os.walk(HERE):
    dirs[:] = [d for d in dirs if d not in ('.tmp', '.git', '.bak_zhinsights')]
    for f in files:
        if f.endswith('.html'):
            htmls.append(os.path.join(root, f))

n_page = 0
for p in htmls:
    s = io.open(p, encoding='utf-8').read()
    if '/tracking.js' in s:
        continue
    if '</head>' not in s:
        continue
    s = s.replace('</head>', '    ' + TAG + '\n</head>', 1)
    io.open(p, 'w', encoding='utf-8', newline='').write(s)
    n_page += 1

# 2) 生成器 head 模板：中文文章/hub、英文文章/hub
GEN = {
    'build_zh_insights.py': [
        ('<meta content="telephone=no" name="format-detection"/>\n<link href="../../assets/style.css" rel="stylesheet"/>',
         '<meta content="telephone=no" name="format-detection"/>\n<link href="../../assets/style.css" rel="stylesheet"/>\n' + TAG),
        ('<meta content="telephone=no" name="format-detection"/>\n<link href="assets/style.css" rel="stylesheet"/>',
         '<meta content="telephone=no" name="format-detection"/>\n<link href="assets/style.css" rel="stylesheet"/>\n' + TAG),
    ],
    'build_insights.py': [
        ('<link rel="stylesheet" href="../../assets/style.css">',
         '<link rel="stylesheet" href="../../assets/style.css">\n' + TAG),
        ('<link rel="stylesheet" href="../assets/style.css">',
         '<link rel="stylesheet" href="../assets/style.css">\n' + TAG),
    ],
}
n_gen = 0
for fn, pairs in GEN.items():
    p = os.path.join(HERE, fn)
    s = io.open(p, encoding='utf-8').read()
    changed = False
    for old, new in pairs:
        if old in s and new not in s:
            s = s.replace(old, new)
            changed = True
    if changed:
        io.open(p, 'w', encoding='utf-8', newline='').write(s)
        n_gen += 1

print('HTML 页注入统计引用:', n_page, '个（共', len(htmls), '页）')
print('生成器模板注入:', n_gen, '个')
