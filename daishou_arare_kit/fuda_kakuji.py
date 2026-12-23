# -*- coding: utf-8 -*-
"""
札の文字「仲羽田」「青年会」の角字風（縦線と横線だけで四角く組む江戸の字形）の輪郭を作る。
既存の書体は使わず、13×13 のます目に描き起こした独自の字形。fuda_fonts_build.py から呼ばれる。
文字コード: UTF-8
"""
N = 13
K, D = 8, 2  # 1ますを K 分割し、墨を D だけ太らせる（線 12 : すき間 4 の太い字にする）
HALF_HANE = ["######", ".....#", ".....#", "####.#", ".....#", ".....#", "####.#", ".....#", ".....#", ".....#", ".....#", "#....#", "######"]
GRID = {
    "仲": ["...#.....#...", "...#.....#...", "####.....#...", "#.....#######", "#..#..#..#..#", "...#..#..#..#", "...#..#..#..#",
           "...#..#######", "...#.....#...", "...#.....#...", "...#.....#...", "...#.....#...", "...#.....#..."],
    "羽": [h + "." + h for h in HALF_HANE],
    "田": ["#############"] + ["#.....#.....#"] * 5 + ["#############"] + ["#.....#.....#"] * 5 + ["#############"],
    "青": ["......#......", ".###########.", "......#......", "..#########..", "......#......", "#############", ".............",
           ".###########.", ".#.........#.", ".###########.", ".#.........#.", ".###########.", ".#.........#."],
    "年": [".############", ".#....#......", "##....#......", "......#......", "..#########..", "..#...#......", "..#...#......",
           "..#...#......", "#############", "......#......", "......#......", "......#......", "......#......"],
    "会": ["......#......", "...#######...", "...#.....#...", "####.....####", ".............", "..#########..", ".............",
           "#############", ".............", "....#........", "....#....#...", "....#....#...", "..#########.."],
}


def fatten(rows):
    """ます目を細かく割り、墨を上下左右に D ずつ太らせた絵にする。"""
    assert len(rows) == N and all(len(r) == N for r in rows), rows
    M = N * K + 2 * D
    g = [[False] * M for _ in range(M)]
    for y in range(N):
        for x in range(N):
            if rows[y][x] == "#":
                for fy in range(y * K, y * K + K + 2 * D):
                    for fx in range(x * K, x * K + K + 2 * D):
                        g[fy][fx] = True
    return g


def loops_of(g):
    """細かいます目の絵から、輪郭の輪（頂点の列）を取り出す。墨のますを右手に見て進む向きでたどる。"""
    M = len(g)
    ink = lambda x, y: 0 <= y < M and 0 <= x < M and g[y][x]
    nxt = {}
    for y in range(M):
        for x in range(M):
            if not ink(x, y):
                continue
            if not ink(x, y - 1): nxt.setdefault((x, y), []).append((x + 1, y))
            if not ink(x + 1, y): nxt.setdefault((x + 1, y), []).append((x + 1, y + 1))
            if not ink(x, y + 1): nxt.setdefault((x + 1, y + 1), []).append((x, y + 1))
            if not ink(x - 1, y): nxt.setdefault((x, y + 1), []).append((x, y))
    loops = []
    while nxt:
        start = next(iter(nxt)); p = start; prev = None; loop = []
        while True:
            outs = nxt[p]
            q = outs[0]
            if len(outs) > 1 and prev is not None:
                # 角だけで接する所は、右へ曲がる方を選んで別々の形に分ける
                dx, dy = p[0] - prev[0], p[1] - prev[1]
                right = (p[0] - dy, p[1] + dx)
                q = right if right in outs else outs[0]
            outs.remove(q)
            if not outs: del nxt[p]
            loop.append(p); prev = p; p = q
            if p == start: break
        # 一直線上の点を省く
        out = [loop[i] for i in range(len(loop)) if (loop[i][0] - loop[i - 1][0]) * (loop[(i + 1) % len(loop)][1] - loop[i][1]) != (loop[i][1] - loop[i - 1][1]) * (loop[(i + 1) % len(loop)][0] - loop[i][0])]
        loops.append(out)
    return loops


def glyphs():
    res = {}
    M = N * K + 2 * D
    u = 1000.0 / M
    for ch, rows in GRID.items():
        outer, inner = [], []
        for lp in loops_of(fatten(rows)):
            area2 = sum(lp[i][0] * lp[(i + 1) % len(lp)][1] - lp[(i + 1) % len(lp)][0] * lp[i][1] for i in range(len(lp)))
            flat = [round((v - M / 2) * u) for p in lp for v in p]
            (outer if area2 > 0 else inner).append(flat)
        res[ch] = {"w": 1000, "h": 1000, "o": outer, "i": inner}
    return res
