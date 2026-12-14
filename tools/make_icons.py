#!/usr/bin/env python3
"""產生全站 favicon / app icon（站長狗頭，圖來源 assets/mascot-head.svg）。輸出到 repo 根目錄與 assets/。"""
import pathlib, io
from playwright.sync_api import sync_playwright
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
HEAD = (ROOT / "assets/mascot-head.svg").read_text(encoding="utf-8")
HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:transparent}
.i{width:512px;height:512px;border-radius:{R};background:radial-gradient(circle at 50% 40%,#3a1060 0,#0a0614 72%);display:grid;place-items:center;overflow:hidden;box-sizing:border-box;border:{B}px solid #ff2bd6}
.i svg{width:{FS}%;height:{FS}%;transform:translateY(2%)}
</style></head><body><div class="i">""" + HEAD + """</div></body></html>"""
def shot(p, radius, fs, border=22):
    p.set_content(HTML.replace("{R}", radius).replace("{FS}", str(fs)).replace("{B}", str(border)))
    return Image.open(io.BytesIO(p.locator(".i").screenshot(omit_background=True))).convert("RGBA")
with sync_playwright() as pw:
    b = pw.chromium.launch(); p = b.new_page(viewport={"width": 512, "height": 512})
    circle = shot(p, "50%", 108, 14)      # 瀏覽器分頁、Google 搜尋結果
    square = shot(p, "0", 80, 0)        # iOS / Android 主畫面（系統自己裁圓角）
    b.close()
circle.save(ROOT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
for n in (48, 96, 192, 512):
    circle.resize((n, n), Image.LANCZOS).save(ROOT / f"assets/icon-{n}.png")
bg = Image.new("RGB", (512, 512), "#111"); bg.paste(square, (0, 0), square)
bg.resize((180, 180), Image.LANCZOS).save(ROOT / "apple-touch-icon.png")
bg.save(ROOT / "assets/icon-maskable-512.png")
print("icons ok")
