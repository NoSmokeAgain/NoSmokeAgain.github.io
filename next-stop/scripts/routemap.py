"""航線圖：底圖 /next-stop/land.svg（東亞，麥卡托，經度 96–147、緯度上限 47.5），這裡只畫航線和標籤。座標在 data/geo.json。"""
import math, html
W, H, L0, L1, TOP = 400, 340, 96, 147, 47.5
K = W / math.radians(L1 - L0)
M = lambda a: math.log(math.tan(math.pi / 4 + math.radians(a) / 2))
xy = lambda lon, lat: (K * math.radians(lon - L0), K * (M(TOP) - M(lat)))
inside = lambda lon, lat: L0 + 1 < lon < L1 - 1 and 8 < lat < TOP - .5
TPE = (121.56, 25.04)
e = lambda s: html.escape(str(s), quote=True)


def route_map(items, label, zoom=False):
    """items: [(名次, 地名, 網址, (lon,lat) 或 None)]；回傳 (svg, 圖外的項目)"""
    tx, ty = xy(*TPE)
    on = [(r, n, u, *xy(*g)) for r, n, u, g in items if g and inside(*g)]
    off = [(r, n, u) for r, n, u, g in items if not (g and inside(*g))]
    h = 19
    B = [dict(r=r, n=n, u=u, x=x, y=y, w=len(n) * 11.5 + 27 + (5 if r > 9 else 0), d=5 if r > 9 else 0, cx=x + (14 if x > tx else -14), cy=y - 12) for r, n, u, x, y in on]
    fixed = [dict(cx=tx, cy=ty + 13, w=34, fixed=1)]
    for _ in range(600):  # 標籤互推到不重疊，留在圖內
        moved = False
        A = B + fixed
        for i, a in enumerate(A):
            for b in A[i + 1:]:
                ox = (a['w'] + b['w']) / 2 + 3 - abs(a['cx'] - b['cx']); oy = h + 3 - abs(a['cy'] - b['cy'])
                if ox > 0 and oy > 0:
                    moved = True
                    k, o = ('cy', oy) if oy * 1.6 < ox else ('cx', ox)
                    s = 1 if (a[k], a.get('r', 0)) >= (b[k], b.get('r', 0)) else -1
                    if not a.get('fixed'): a[k] += s * o * .5
                    if not b.get('fixed'): b[k] -= s * o * .5
        for a in B:
            a['cx'] = min(max(a['cx'], a['w'] / 2 + 3), W - a['w'] / 2 - 3); a['cy'] = min(max(a['cy'], h / 2 + 3), H - h / 2 - 3)
        if not moved: break
    R = P = ''
    for i, b in enumerate(B):
        mx, my = (tx + b['x']) / 2, (ty + b['y']) / 2; dx, dy = b['x'] - tx, b['y'] - ty
        c = .16 if dx > 0 else -.16
        R += f'<path class="rt" pathLength="1" style="--i:{i}" d="M{tx:.1f},{ty:.1f}Q{mx + dy * c:.1f},{my - dx * c:.1f} {b["x"]:.1f},{b["y"]:.1f}"/>'
        P += (f'<a href="{e(b["u"])}" aria-label="第 {b["r"]} 名 {e(b["n"])}"><path class="ld" d="M{b["x"]:.1f},{b["y"]:.1f}L{b["cx"]:.1f},{b["cy"]:.1f}"/><circle class="pt" cx="{b["x"]:.1f}" cy="{b["y"]:.1f}" r="2.6"/>'
              f'<rect x="{b["cx"] - b["w"] / 2:.1f}" y="{b["cy"] - h / 2:.1f}" width="{b["w"]:.1f}" height="{h}" rx="4"/>'
              f'<text class="no" x="{b["cx"] - b["w"] / 2 + 10.5 + b["d"] / 2:.1f}" y="{b["cy"] + 4:.1f}">{b["r"]}</text><text class="nm" x="{b["cx"] - b["w"] / 2 + 20 + b["d"]:.1f}" y="{b["cy"] + 4:.1f}">{e(b["n"])}</text></a>')
    vb = (0, 0, W, H)
    if zoom and B:  # 只有一條航線：拉近到航線附近
        xs = [tx - 30, tx + 30] + [v for b in B for v in (b['cx'] - b['w'] / 2, b['cx'] + b['w'] / 2, b['x'])]
        ys = [ty - 20, ty + 30] + [v for b in B for v in (b['cy'] - h / 2, b['y'])]
        vw = min(W, max(250, max(xs) - min(xs) + 40, (max(ys) - min(ys) + 30) * 2)); vh = min(H, max(vw / 2, max(ys) - min(ys) + 30))
        vb = (min(max((max(xs) + min(xs) - vw) / 2, 0), W - vw), min(max((max(ys) + min(ys) - vh) / 2, 0), H - vh), vw, vh)
    X, Y, VW, VH = vb
    G = lambda i, a: f'<linearGradient id="{i}" {a}><stop offset="0" stop-color="#000"/><stop offset=".12" stop-color="#fff"/><stop offset=".88" stop-color="#fff"/><stop offset="1" stop-color="{"#000" if i == "fx" else "#fff"}"/></linearGradient>'
    fade = (f'<defs>{G("fx", "x2=\"1\"")}{G("fy", "x2=\"0\" y2=\"1\"")}<mask id="mx" maskUnits="userSpaceOnUse" x="{X:.1f}" y="{Y:.1f}" width="{VW:.1f}" height="{VH:.1f}"><rect class="mk" x="{X:.1f}" y="{Y:.1f}" width="{VW:.1f}" height="{VH:.1f}" fill="url(#fx)"/></mask>'
            f'<mask id="my" maskUnits="userSpaceOnUse" x="{X:.1f}" y="{Y:.1f}" width="{VW:.1f}" height="{VH:.1f}"><rect class="mk" x="{X:.1f}" y="{Y:.1f}" width="{VW:.1f}" height="{VH:.1f}" fill="url(#fy)"/></mask></defs>')
    svg = (f'<svg class="map" viewBox="{X:.1f} {Y:.1f} {VW:.1f} {VH:.1f}" role="group" aria-label="{e(label)}">{fade}<g mask="url(#mx)"><g mask="url(#my)"><image href="/next-stop/land.svg?v=3" width="{W}" height="{H}"/></g></g>{R}{P}'
           f'<circle class="tpe" cx="{tx:.1f}" cy="{ty:.1f}" r="4"/><text class="tp" x="{tx:.1f}" y="{ty + 17:.1f}">台北</text></svg>')
    return svg, off


def card_map(points, land):
    """圖卡右上角的航線圖：只畫線和點，前三名的點大一點。points: 依名次的 (lon,lat) 或 None"""
    tx, ty = xy(*TPE); o = ''
    for i, g in enumerate(points):
        if not (g and inside(*g)): continue
        x, y = xy(*g); dx, dy = x - tx, y - ty; c = .16 if dx > 0 else -.16
        o += f'<path class="r" d="M{tx:.1f},{ty:.1f}Q{(tx + x) / 2 + dy * c:.1f},{(ty + y) / 2 - dx * c:.1f} {x:.1f},{y:.1f}"/><circle class="p" cx="{x:.1f}" cy="{y:.1f}" r="{2.6 if i < 3 else 1.7}"/>'
    d = land.split(' d="')[1].split('"')[0]
    return f'<svg class="m" viewBox="60 14 340 226" preserveAspectRatio="xMaxYMid meet"><path class="l" d="{d}"/>{o}<circle class="t" cx="{tx:.1f}" cy="{ty:.1f}" r="3"/></svg>'
