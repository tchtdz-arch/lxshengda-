"""把新转子图写入 rotor-body.webp（1600x900），并给引用加 ?v=hd 破缓存。幂等。"""
import io
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
SRC = Path(r"C:\Users\tcht\.workbuddy\clipboard-images\clipboard-2026-11-16T14-26-01-793Z-0d8adb9c.png")
OUT = ROOT / "rotor-body.webp"
W, H = 1600, 900


def build_image():
    im = Image.open(SRC).convert("RGB")
    # 裁到精确 16:9（居中裁掉少量像素），再缩放到 1600x900
    tw, th = im.size
    target = W / H
    if tw / th > target:
        nw = int(th * target)
        x0 = (tw - nw) // 2
        im = im.crop((x0, 0, x0 + nw, th))
    else:
        nh = int(tw / target)
        y0 = (th - nh) // 2
        im = im.crop((0, y0, tw, y0 + nh))
    im = im.resize((W, H), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=90, method=6)
    data = buf.getvalue()
    OUT.write_bytes(data)
    print(f"wrote {OUT.name}: {W}x{H}, {len(data)/1024:.1f} KB (was 8.5 KB)")


PAGES = [
    "flywheel-rotor.html", "products.html", "forgings.html", "cylinder-barrel.html",
    "en/flywheel-rotor.html", "en/products.html", "en/forgings.html", "en/cylinder-barrel.html",
]

REPL = [
    ('src="rotor-body.webp"', 'src="rotor-body.webp?v=hd"'),
    ('src="../rotor-body.webp"', 'src="../rotor-body.webp?v=hd"'),
    ("openLightbox('rotor-body.webp'", "openLightbox('rotor-body.webp?v=hd'"),
    ('openLightbox(\'../rotor-body.webp\'', 'openLightbox(\'../rotor-body.webp?v=hd\''),
]


def bust_cache():
    changed = 0
    for rel in PAGES:
        p = ROOT / rel
        s = p.read_text(encoding="utf-8")
        o = s
        for a, b in REPL:
            s = s.replace(a, b)
        if s != o:
            p.write_text(s, encoding="utf-8")
            changed += 1
            print("updated", rel)
    print(f"pages changed: {changed}/{len(PAGES)}")


if __name__ == "__main__":
    build_image()
    bust_cache()
