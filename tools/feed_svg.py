"""把 assets/mascot.svg 轉成首頁「餵站長狗」用的內嵌 SVG：尾巴、頭可以動，旁邊加碗和罐罐。"""
import re, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent

def feed_svg():
    s = (ROOT / "assets/mascot.svg").read_text(encoding="utf-8")
    s = s.replace('id="', 'id="f-').replace("url(#", "url(#f-")
    defs = s[s.index("<defs>"):s.index("</defs>") + 7]
    body = s[s.index("</defs>") + 7:s.index("<!-- rim lights -->")]
    body = re.sub(r'(<!-- tail -->\s*)(<path[^>]*/>)', r'\1<g class="tail">\2</g>', body, count=1)
    i = body.index("<!-- head group"); j = body.index('<g transform="translate(0 0)">', i)
    body = body[:j] + '<g class="head">' + body[j + len('<g transform="translate(0 0)">'):]
    # 嘴巴張開（吃的時候顯示）
    body = body.replace("<!-- nose / mouth -->", '<ellipse class="mouth" cx="58.5" cy="88" rx="5" ry="0" fill="#5a1a1a"/>\n <!-- nose / mouth -->')
    sh = re.search(r'<ellipse cx="160" cy="224"[^>]*/>', body).group(0)
    body = body.replace(sh, "")
    bowl = ('<g class="bowl"><ellipse cx="8" cy="226" rx="40" ry="6" fill="#000" opacity=".35"/>'
            '<path d="M-28 204 L44 204 L36 224 L-20 224 Z" fill="#d94f7d"/><path d="M-28 204 L44 204 L42 209 L-26 209 Z" fill="#ff8fb3"/>'
            '<ellipse cx="8" cy="204" rx="36" ry="5" fill="#3a1424"/>'
            '<g class="kib">' + "".join(f'<circle cx="{x}" cy="{y}" r="3.6" fill="{c}"/>' for x, y, c in
              [(-12, 203, "#a8642c"), (-4, 201, "#c27a3a"), (4, 202, "#9a5826"), (12, 200, "#c27a3a"), (20, 203, "#a8642c"), (28, 202, "#b86e32"), (0, 198, "#b86e32"), (16, 197, "#a8642c")]) +
            '</g></g>')
    can = ('<g class="tx"><g class="ty"><g class="tr">'
           '<path d="M-10 -3 L10 -3 C12 -9 19 -8 18 -3 C22 -2 22 4 18 4 C19 9 12 10 10 4 L-10 4 C-12 10 -19 9 -18 4 C-22 4 -22 -2 -18 -3 C-19 -8 -12 -9 -10 -3 Z" fill="#f6e3c4" stroke="#b07a3c" stroke-width="1.2"/>'
           '</g></g></g>')
    fx = ('<g class="hearts"><text x="96" y="30">❤</text><text x="112" y="14">❤</text><text x="84" y="8">❤</text></g>'
          '<text class="crunch" x="0" y="122" font-size="13" font-weight="900" fill="#ffe14d" font-family="sans-serif">喀滋喀滋</text>')
    return (f'<svg class="feedsvg" viewBox="-10 0 290 240" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="站長狗">{defs}'
            f'<ellipse cx="150" cy="224" rx="100" ry="8" fill="#000" opacity=".35"/><g class="dog">{body}</g>{can}{fx}</svg>')

if __name__ == "__main__":
    print(feed_svg())

def hero_svg():
    """首頁主視覺的站長狗：搖尾巴、喘氣吐舌、眨眼、歪頭、跳，點一下會轉圈。"""
    s = (ROOT / "assets/mascot.svg").read_text(encoding="utf-8")
    s = s.replace('id="', 'id="h-').replace("url(#", "url(#h-")
    defs = s[s.index("<defs>"):s.index("</defs>") + 7]
    body = s[s.index("</defs>") + 7:s.index("<!-- rim lights -->")]
    body = re.sub(r'(<!-- tail -->\s*)(<path[^>]*/>)', r'\1<g class="h-tail">\2</g>', body, count=1)
    i = body.index("<!-- head group"); j = body.index('<g transform="translate(0 0)">', i)
    body = body[:j] + '<g class="h-head">' + body[j + len('<g transform="translate(0 0)">'):]
    a = body.index("<!-- eyes -->"); b = body.index("<!-- nose / mouth -->")
    body = body[:a] + '<g class="h-eyes">' + body[a:b] + '</g>\n ' + body[b:]
    body = body.replace("<!-- nose / mouth -->", '<path class="h-tongue" d="M54 85 C54 93 63 93 63 85 Z" fill="#ff6f91" stroke="#d94f7d" stroke-width=".8"/>\n <!-- nose / mouth -->')
    body = re.sub(r'<ellipse cx="160" cy="224"[^>]*/>', "", body)
    return (f'<svg class="herosvg" viewBox="0 0 300 240" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="站長狗">{defs}'
            f'<ellipse class="h-shadow" cx="160" cy="224" rx="100" ry="8" fill="#000" opacity=".4"/>'
            f'<g class="h-jump"><g class="h-dog">{body}</g></g></svg>')
