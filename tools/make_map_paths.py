"""Dev-only: regenerate site/vendor/world-110m-paths.json.

Inputs (not committed): world-atlas@2.0.2 countries-110m.json (Natural Earth, public domain)
and i18n-iso-countries@7.11.0 codes.json (MIT) for ISO numeric -> ISO-3.

    python tools/make_map_paths.py path/to/countries-110m.json path/to/codes.json

Projects outlines with Natural Earth I, drops Antarctica, keys paths by ISO-3.
"""
import json
import math
import sys


def split_antimeridian(pts, jump=300):
    """Rings that cross the date line (Russia, Fiji) would draw a line across the map.
    Natural Earth cuts them at 180 degrees, so each run on one side closes along the edge."""
    n = len(pts)
    cuts = [i for i in range(n) if abs(pts[i][0] - pts[i - 1][0]) > jump]
    if not cuts:
        return [pts]
    pts = pts[cuts[0]:] + pts[:cuts[0]]
    runs, cur = [], [pts[0]]
    for a, b in zip(pts, pts[1:]):
        if abs(b[0] - a[0]) > jump:
            runs.append(cur)
            cur = []
        cur.append(b)
    runs.append(cur)
    return [r for r in runs if len(r) > 2]


def main(topo_path: str, codes_path: str, out="site/vendor/world-110m-paths.json") -> None:
    t = json.load(open(topo_path))
    num_to_a3 = {c[2]: c[1] for c in json.load(open(codes_path))}
    sx, sy = t["transform"]["scale"]
    tx, ty = t["transform"]["translate"]
    arcs = []
    for a in t["arcs"]:
        x = y = 0
        pts = []
        for dx, dy in a:
            x += dx
            y += dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)

    def proj(lon, lat):
        p, l = math.radians(lat), math.radians(lon)
        p2 = p * p
        p4 = p2 * p2
        x = l * (0.8707 - 0.131979 * p2 + p4 * (-0.013791 + p4 * (0.003971 * p2 - 0.001529 * p4)))
        y = p * (1.007226 + p2 * (0.015085 + p4 * (-0.044475 + 0.028874 * p2 - 0.005916 * p4)))
        return 480 + x * 150, 250 - y * 150

    def ring(idx):
        pts = []
        for i in idx:
            a = arcs[i] if i >= 0 else arcs[~i][::-1]
            pts.extend(a if not pts else a[1:])
        return pts

    paths, xs, ys = {}, [], []
    for g in t["objects"]["countries"]["geometries"]:
        a3 = num_to_a3.get(g.get("id"))
        if not a3 or a3 == "ATA":
            continue
        polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
        d = ""
        for poly in polys:
            for r in poly:
                for xy in split_antimeridian([proj(*p) for p in ring(r)]):
                    xs += [p[0] for p in xy]
                    ys += [p[1] for p in xy]
                    d += "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in xy) + "Z"
        paths[a3] = d
    vb = [round(min(xs)), round(min(ys)), round(max(xs) - min(xs)), round(max(ys) - min(ys))]
    json.dump({"viewBox": vb, "paths": paths}, open(out, "w"), separators=(",", ":"))
    print(f"{len(paths)} outlines -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
