# -*- coding: utf-8 -*-
"""
札ロゴの中の文字「仲羽田」「青年会」を別の書体に差し替えるためのデータ fuda_fonts.json を作る。

  1) fuda_logo_teal.svg から、もとの彫り文字（6文字）の位置・大きさ・傾きを測る
  2) 書体ファイル（SIL Open Font License のもの）から 6 文字ぶんの輪郭だけを取り出す

使い方:  python fuda_fonts_build.py <書体ファイルを置いたフォルダ>
必要:    pip install fonttools svgelements
書体ファイルそのものはリポジトリに入れない（輪郭 6 文字ぶんだけを fuda_fonts.json に持つ）。
文字コード: UTF-8
"""
import json, math, re, sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from svgelements import Path as SvgPath, Move, Close

here = Path(__file__).resolve().parent
FONT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "fonts"

# 画面に出す名前, ファイル名, 使う書体の名前（出典表示用）
FONTS = [
    ("gothic", "極太ゴシック", "DelaGothicOne-Regular.ttf", "Dela Gothic One"),
    ("fude", "筆文字", "YujiSyuku-Regular.ttf", "Yuji Syuku"),
    ("mincho", "太明朝", "ShipporiMincho-ExtraBold.ttf", "Shippori Mincho"),
    ("maru", "丸ゴシック", "MPLUSRounded1c-Black.ttf", "M PLUS Rounded 1c"),
    ("antique", "アンチック", "ZenAntique-Regular.ttf", "Zen Antique"),
    ("ikioi", "勢い文字", "ReggaeOne-Regular.ttf", "Reggae One"),
    ("tegaki", "手書き太字", "PottaOne-Regular.ttf", "Potta One"),
    ("magic", "マジック", "YuseiMagic-Regular.ttf", "Yusei Magic"),
]
CHARS = "仲羽田青年会"


def area2(pts):
    return sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))


def measure_layout():
    svg = (here / "fuda_logo_teal.svg").read_text(encoding="utf-8")
    d = re.search(r'\bd="([^"]+)"', svg).group(1)
    holes = []
    for sub in re.split(r"(?=M)", d):
        sub = sub.strip()
        if not sub:
            continue
        sp = SvgPath(sub)
        n = max(40, int(sp.length() / 1.8))
        pts = [(sp.point(i / n).x, sp.point(i / n).y) for i in range(n)]
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        a = area2(pts)
        # アプリ（app_template.html の buildFudaSolidSilhouetteData）と同じ見分け方
        if a > 0:
            continue
        if min(xs) < 15 or max(xs) < 70 or max(xs) > 535 or min(xs) > 485:
            continue
        if min(ys) >= 165 and a < -4000:
            holes.append(pts)
    tags = {"L": [], "R": []}
    for pts in holes:
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        # 2枚の札は斜めに並ぶので、中心を結ぶ線の左右で分ける
        tags["L" if cx < 247 + (cy - 249) * 0.078 else "R"].append(pts)
    out = []
    for key, text in (("L", CHARS[:3]), ("R", CHARS[3:])):
        allp = [p for pts in tags[key] for p in pts]
        mx = sum(p[0] for p in allp) / len(allp); my = sum(p[1] for p in allp) / len(allp)
        sxx = sum((p[0] - mx) ** 2 for p in allp); syy = sum((p[1] - my) ** 2 for p in allp)
        sxy = sum((p[0] - mx) * (p[1] - my) for p in allp)
        th = 0.5 * math.atan2(2 * sxy, sxx - syy)  # 文字が並ぶ向き
        ax = (math.cos(th), math.sin(th))
        if ax[1] < 0:
            ax = (-ax[0], -ax[1])  # 上から下へ
        px = (ax[1], -ax[0])  # 並ぶ向きに直角（文字の横方向）
        if px[0] < 0:
            px = (-px[0], -px[1])
        pieces = []
        for pts in tags[key]:
            al = [(p[0] - mx) * ax[0] + (p[1] - my) * ax[1] for p in pts]
            pe = [(p[0] - mx) * px[0] + (p[1] - my) * px[1] for p in pts]
            pieces.append([min(al), max(al), min(pe), max(pe)])
        pieces.sort()
        chars = [pc[:] for pc in pieces]
        while len(chars) > 3:  # すき間がいちばん狭い隣どうしを同じ文字としてまとめる
            k = min(range(len(chars) - 1), key=lambda i: chars[i + 1][0] - chars[i][1])
            c, n = chars[k], chars.pop(k + 1)
            c[1] = max(c[1], n[1]); c[2] = min(c[2], n[2]); c[3] = max(c[3], n[3])
        assert len(chars) == 3, (key, len(chars), pieces)
        for ch, c in zip(text, chars):
            ca = (c[0] + c[1]) / 2; cp = (c[2] + c[3]) / 2
            out.append({
                "ch": ch,
                "x": round(mx + ca * ax[0] + cp * px[0], 2), "y": round(my + ca * ax[1] + cp * px[1], 2),
                "w": round(c[3] - c[2], 2), "h": round(c[1] - c[0], 2),
                "rot": round(math.degrees(math.atan2(ax[1], ax[0])) - 90, 2),
            })
    return out


def flatten(rec, tol):
    contours, cur, pos = [], [], (0, 0)
    def add(p):
        if not cur or (abs(cur[-1][0] - p[0]) + abs(cur[-1][1] - p[1])) > 1e-6:
            cur.append(p)
    def seg(n, f):
        for i in range(1, n + 1):
            add(f(i / n))
    for op, args in rec:
        if op == "moveTo":
            if len(cur) > 2: contours.append(cur)
            cur = [args[0]]; pos = args[0]
        elif op == "lineTo":
            add(args[0]); pos = args[0]
        elif op == "qCurveTo":
            pts = list(args)
            # TrueType の連続した制御点は、あいだに曲線上の点を補う
            on = pos
            for i, c in enumerate(pts[:-1]):
                nxt = pts[i + 1]
                e = nxt if i == len(pts) - 2 else ((c[0] + nxt[0]) / 2, (c[1] + nxt[1]) / 2)
                dd = math.hypot(on[0] - 2 * c[0] + e[0], on[1] - 2 * c[1] + e[1])
                n = max(1, int(math.ceil(math.sqrt(dd / (4 * tol)))))
                o = on
                seg(n, lambda t, o=o, c=c, e=e: ((1 - t) ** 2 * o[0] + 2 * (1 - t) * t * c[0] + t * t * e[0], (1 - t) ** 2 * o[1] + 2 * (1 - t) * t * c[1] + t * t * e[1]))
                on = e
            pos = on
        elif op == "curveTo":
            c1, c2, e = args
            dd = max(math.hypot(pos[0] - 2 * c1[0] + c2[0], pos[1] - 2 * c1[1] + c2[1]), math.hypot(c1[0] - 2 * c2[0] + e[0], c1[1] - 2 * c2[1] + e[1]))
            n = max(1, int(math.ceil(math.sqrt(3 * dd / (4 * tol)))))
            o = pos
            seg(n, lambda t, o=o: tuple((1 - t) ** 3 * o[k] + 3 * (1 - t) ** 2 * t * c1[k] + 3 * (1 - t) * t * t * c2[k] + t ** 3 * e[k] for k in (0, 1)))
            pos = e
        elif op in ("closePath", "endPath"):
            if len(cur) > 2: contours.append(cur)
            cur = []
    if len(cur) > 2: contours.append(cur)
    return contours


def inside(p, poly):
    x, y = p; c = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def glyphs_of(path):
    font = TTFont(str(path), lazy=True)
    upm = font["head"].unitsPerEm
    cmap = font.getBestCmap(); gs = font.getGlyphSet()
    res = {}
    for ch in CHARS:
        pen = DecomposingRecordingPen(gs)
        gs[cmap[ord(ch)]].draw(pen)
        cs = flatten(pen.value, upm * 0.0022)
        xs = [p[0] for c in cs for p in c]; ys = [p[1] for c in cs for p in c]
        cx = (min(xs) + max(xs)) / 2; cy = (min(ys) + max(ys)) / 2
        outer, inner = [], []
        for i, c in enumerate(cs):
            depth = sum(1 for j, o in enumerate(cs) if j != i and inside(c[0], o))
            # 文字の中心を原点、下向きを正、1em = 1000 にそろえる
            q = [[round((p[0] - cx) / upm * 1000), round(-(p[1] - cy) / upm * 1000)] for p in c]
            (inner if depth % 2 else outer).append([v for p in q for v in p])
        res[ch] = {"w": round((max(xs) - min(xs)) / upm * 1000), "h": round((max(ys) - min(ys)) / upm * 1000), "o": outer, "i": inner}
    return res


def main():
    data = {"layout": measure_layout(), "fonts": []}
    for fid, label, fn, credit in FONTS:
        data["fonts"].append({"id": fid, "label": label, "credit": credit, "g": glyphs_of(FONT_DIR / fn)})
    # 角字風は書体ファイルを使わず、fuda_kakuji.py のます目から作る
    import fuda_kakuji
    data["fonts"].append({"id": "kakuji", "label": "角字風", "credit": "original", "g": fuda_kakuji.glyphs()})
    out = here / "fuda_fonts.json"
    out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("wrote", out.name, out.stat().st_size, "bytes")
    for c in data["layout"]:
        print(c)


if __name__ == "__main__":
    main()
