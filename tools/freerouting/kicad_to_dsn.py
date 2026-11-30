#!/usr/bin/env python3
"""Export a KiCad 10 board (.kicad_pcb) to a Specctra DSN file for Freerouting.

This KiCad build has no DSN export on its command line, so this script reads the board file
directly. Every pad is written at its absolute position with its own shape, so each footprint
becomes one image placed at its origin with no rotation. Existing tracks and vias go into the
wiring section as protected, so Freerouting keeps them and only adds to them. Rule areas that
keep copper out become keepouts. Layers named with --plane become power planes for one net,
which Freerouting reaches with vias. The ground pour itself is added in KiCad afterwards.

Rounded-rectangle, oval and custom pads are written with their true outlines. Copper drawn
inside footprints (net-tie bridges, printed antennas) becomes a keepout. --edge-clearance
shrinks the routing boundary so new copper keeps the project's distance from the board edge.
--hole-clearance draws vias larger in the DSN only, so Freerouting's copper gap also keeps the
project's via-hole-to-copper gap. Via names carry the real size for the importer.

Usage:
  kicad_to_dsn.py BOARD.kicad_pcb OUT.dsn [--plane In1.Cu=GND] [--width 0.2] [--clearance 0.12]
                  [--edge-clearance 0.5] [--hole-clearance 0.25] [--via 0.6:0.3 ...]
                  [--net-width NET=WIDTH ...] [--skip-net NET ...]

Commands used for the rev D devkit boards (Freerouting CLI: -de IN.dsn -do OUT.ses -mp PASSES):
  kicad_to_dsn.py boards/neurband_d_afe/neurband_d_afe.kicad_pcb afe.dsn --plane In1.Cu=GND
      --width 0.15 --clearance 0.12 --edge-clearance 0.5 --hole-clearance 0.2 --via 0.45:0.2
      --net-width VOUT1=0.25 --net-width VOUT2=0.25
  kicad_to_dsn.py boards/neurband_d_devkit/neurband_d_devkit.kicad_pcb centre.dsn --plane In1.Cu=GND
      --width 0.2 --clearance 0.12 --edge-clearance 0.5 --hole-clearance 0.25 --via 0.5:0.3
      --net-width VBAT=0.3 --net-width /VBUS=0.3 --net-width VBUSIN=0.3 --net-width VBUSOUT=0.3
      --net-width VSYS=0.3 --net-width VOUT1=0.25 --net-width VOUT2=0.25
"""
import argparse
import math
import re
import sys

UM = 1000.0  # DSN units are micrometres


def parse(text):
    tok = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+')
    stack = [[]]
    for m in tok.finditer(text):
        t = m.group(0)
        if t == "(":
            stack.append([])
        elif t == ")":
            item = stack.pop()
            stack[-1].append(item)
        else:
            stack[-1].append(t[1:-1].replace('\\"', '"') if t[0] == '"' else t)
    return stack[0][0]


def kids(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def kid(node, key):
    found = kids(node, key)
    return found[0] if found else None


def val(node, key, default=None):
    k = kid(node, key)
    return k[1] if k is not None and len(k) > 1 else default


def rot(x, y, deg):
    """KiCad's rotation: positive angles turn counter-clockwise on screen (y down)."""
    a = math.radians(deg)
    return x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)


def q(name):
    return '"' + name.replace('"', "'") + '"'


def u(mm):
    return f"{mm * UM:.1f}"


def copper_layers(board):
    layers = []
    for entry in kid(board, "layers")[1:]:
        if isinstance(entry, list) and len(entry) >= 3 and entry[1].endswith(".Cu"):
            layers.append(entry[1])
    order = {"F.Cu": -1, "B.Cu": 999}
    return sorted(layers, key=lambda n: order.get(n, int(re.sub(r"\D", "", n) or 0)))


def outline(board):
    """Chain Edge.Cuts lines and arcs into one closed polygon (arcs sampled every 10 degrees)."""
    pieces = []
    for kind in ("gr_line", "gr_arc"):
        for g in kids(board, kind):
            if val(g, "layer") != "Edge.Cuts":
                continue
            s = tuple(map(float, kid(g, "start")[1:3]))
            e = tuple(map(float, kid(g, "end")[1:3]))
            if kind == "gr_line":
                pieces.append([s, e])
            else:
                m = tuple(map(float, kid(g, "mid")[1:3]))
                pieces.append(arc_points(s, m, e))
    if not pieces:
        raise SystemExit("no Edge.Cuts outline")
    poly = pieces.pop(0)
    while pieces:
        end = poly[-1]
        for i, p in enumerate(pieces):
            if math.dist(p[0], end) < 1e-3:
                poly += p[1:]
                pieces.pop(i)
                break
            if math.dist(p[-1], end) < 1e-3:
                poly += list(reversed(p))[1:]
                pieces.pop(i)
                break
        else:
            raise SystemExit(f"outline is not closed near {end}")
    return poly[:-1] if math.dist(poly[0], poly[-1]) < 1e-3 else poly


def arc_points(s, m, e):
    ax, ay = s
    bx, by = m
    cx, cy = e
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    r = math.dist((ux, uy), s)
    a0 = math.atan2(ay - uy, ax - ux)
    am = math.atan2(by - uy, bx - ux)
    a1 = math.atan2(cy - uy, cx - ux)

    def norm(a):
        return a % (2 * math.pi)
    ccw = norm(am - a0) < norm(a1 - a0)
    span = norm(a1 - a0) if ccw else -norm(a0 - a1)
    n = max(2, int(abs(math.degrees(span)) / 10))
    return [(ux + r * math.cos(a0 + span * k / n), uy + r * math.sin(a0 + span * k / n)) for k in range(n + 1)]


def inset(poly, d):
    """Move each edge of a convex outline inward by d and join neighbouring edges at their crossing."""
    if d <= 0:
        return list(poly)
    n = len(poly)
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    sign = 1 if area > 0 else -1
    lines = []
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        L = math.hypot(x2 - x1, y2 - y1)
        if L < 1e-9:
            continue
        nx, ny = -(y2 - y1) / L * sign, (x2 - x1) / L * sign  # inward normal
        lines.append(((x1 + nx * d, y1 + ny * d), ((x2 - x1) / L, (y2 - y1) / L)))
    out = []
    for i in range(len(lines)):
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        den = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(den) < 1e-9:
            out.append(p2)
            continue
        s = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
        out.append((p1[0] + d1[0] * s, p1[1] + d1[1] * s))
    return out


def footprint_place(fp):
    """Origin and rotation of a footprint. KiCad 10 writes (transform (translate x y) (rotate a) ...);
    older files write (at x y a). Back-side pads are already stored mirrored in the file."""
    tr = kid(fp, "transform")
    if tr is not None:
        t = kid(tr, "translate")
        r = kid(tr, "rotate")
        return float(t[1]), float(t[2]), float(r[1]) if r is not None else 0.0
    at = kid(fp, "at")
    return float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0


def hull(points):
    """Convex hull (monotone chain), counter-clockwise."""
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def rounded(points, r, steps=24):
    """Points grown by radius r: each point becomes a polygon drawn just outside a circle of
    radius r, so the hull of the result covers the true rounded copper."""
    if r <= 1e-9:
        return list(points)
    rr = r / math.cos(math.pi / steps)
    out = []
    for x, y in points:
        for k in range(steps):
            a = 2 * math.pi * (k + 0.5) / steps
            out.append((round(x + rr * math.cos(a), 5), round(y + rr * math.sin(a), 5)))
    return out


def pad_outline(pad):
    """Copper outline of a pad in its own frame (unrotated, KiCad y down) as (points, radius),
    or None for a plain circle. The true copper is the convex hull of the points grown by radius."""
    shape = pad[3]
    w, h = map(float, kid(pad, "size")[1:3])
    if shape == "circle":
        return None
    if shape == "oval":
        if abs(w - h) < 1e-6:
            return None
        r = min(w, h) / 2
        return [(-w / 2 + r, -h / 2 + r), (w / 2 - r, -h / 2 + r), (w / 2 - r, h / 2 - r), (-w / 2 + r, h / 2 - r)], r
    if shape == "roundrect":
        r = float(val(pad, "roundrect_rratio", 0.25)) * min(w, h)
        return [(-w / 2 + r, -h / 2 + r), (w / 2 - r, -h / 2 + r), (w / 2 - r, h / 2 - r), (-w / 2 + r, h / 2 - r)], r
    if shape == "custom" and kid(pad, "primitives") is not None:
        pts, r = [], 0.0
        for prim in kid(pad, "primitives")[1:]:
            if prim[0] != "gr_poly":
                raise SystemExit(f"custom pad primitive {prim[0]} is not handled")
            r = max(r, float(val(prim, "width", 0)) / 2)
            pts += [(float(xy[1]), float(xy[2])) for xy in kids(kid(prim, "pts"), "xy")]
        # the anchor pad is small and lies inside the polygon for the pads on these boards
        return pts, r
    return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], 0.0


def pad_shape(pad, layer):
    """One DSN shape for a pad on one layer, relative to the pad centre, y up."""
    w = float(kid(pad, "size")[1])
    at = kid(pad, "at")
    prot = float(at[3]) if len(at) > 3 else 0.0
    ol = pad_outline(pad)
    if ol is None:
        return f"(circle {layer} {u(w)})"
    pts, r = ol
    poly = hull(rounded(pts, r))
    out = []
    for cx, cy in poly:
        x, y = rot(cx, cy, prot)
        out += [u(x), u(-y)]
    return f"(polygon {layer} 0 {' '.join(out)})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("board")
    ap.add_argument("out")
    ap.add_argument("--plane", action="append", default=[], help="LAYER=NET, e.g. In1.Cu=GND")
    ap.add_argument("--width", type=float, default=0.2)
    ap.add_argument("--clearance", type=float, default=0.12)
    ap.add_argument("--edge-clearance", type=float, default=0.0,
                    help="copper to board edge in mm; the routing boundary is shrunk to keep it")
    ap.add_argument("--hole-clearance", type=float, default=0.0,
                    help="via hole to other copper in mm; vias are drawn larger in the DSN to keep it")
    ap.add_argument("--via", action="append", default=[], help="DIAMETER:DRILL in mm, first one preferred")
    ap.add_argument("--skip-net", action="append", default=[])
    ap.add_argument("--net-width", action="append", default=[], help="NET=WIDTH in mm, e.g. VSYS=0.3")
    args = ap.parse_args()

    board = parse(open(args.board).read())
    layers = copper_layers(board)
    planes = dict(p.split("=", 1) for p in args.plane)
    poly = outline(board)
    vias = [tuple(map(float, v.split(":"))) for v in (args.via or ["0.6:0.3"])]

    images, placements, padstacks = [], [], {}
    netpins = {}

    def padstack_for(pad):
        layers_spec = kid(pad, "layers")[1:]
        if any(l in ("*.Cu", "F&B.Cu") for l in layers_spec):
            pl = layers
        else:
            pl = [l for l in layers_spec if l in layers]
        if not pl:
            return None
        body = " ".join(f"(shape {pad_shape(pad, l)})" for l in pl)
        key = body
        if key not in padstacks:
            padstacks[key] = f"Pad_{len(padstacks)}"
        return padstacks[key]

    for n, fp in enumerate(kids(board, "footprint")):
        ref = None
        for p in kids(fp, "property"):
            if p[1] == "Reference":
                ref = p[2]
        fx, fy, frot = footprint_place(fp)
        pins = []
        seen = {}
        for pad in kids(fp, "pad"):
            ps = padstack_for(pad)
            if ps is None:
                continue
            px, py = map(float, kid(pad, "at")[1:3])
            ax, ay = rot(px, py, frot)
            num = pad[1] or "~"
            seen[num] = seen.get(num, 0) + 1
            pname = num if seen[num] == 1 else f"{num}@{seen[num] - 1}"
            pins.append(f"      (pin {ps} {q(pname)} {u(ax)} {u(-ay)})")
            net = val(pad, "net")
            if net and not net.startswith("unconnected-"):
                netpins.setdefault(net, []).append(f"{q(ref)}-{q(pname)}")
        image = f"IMG_{n}_{ref}"
        images.append(f"    (image {q(image)}\n" + "\n".join(pins) + "\n    )")
        placements.append(f"    (component {q(image)} (place {q(ref)} {u(fx)} {u(-fy)} front 0))")

    def via_dia(d, drill):
        # the DSN via is drawn large enough that Freerouting's copper gap also keeps the hole gap
        return max(d, drill + 2 * (args.hole_clearance - args.clearance))

    via_stacks = []
    for d, drill in vias:
        name = f"Via_{int(round(d * 1000))}_{int(round(drill * 1000))}"
        shapes = " ".join(f"(shape (circle {l} {u(via_dia(d, drill))}))" for l in layers)
        via_stacks.append((name, f"    (padstack {q(name)} {shapes} (attach off))"))

    wiring = []
    existing_vias = {}
    for seg in kids(board, "segment"):
        s = list(map(float, kid(seg, "start")[1:3]))
        e = list(map(float, kid(seg, "end")[1:3]))
        w = float(val(seg, "width"))
        net = val(seg, "net")
        wiring.append(f"    (wire (path {val(seg, 'layer')} {u(w)} {u(s[0])} {u(-s[1])} {u(e[0])} {u(-e[1])})"
                      f" (net {q(net)}) (type protect))")
    for v in kids(board, "via"):
        x, y = map(float, kid(v, "at")[1:3])
        d, drill = float(val(v, "size")), float(val(v, "drill"))
        name = f"Via_{int(round(d * 1000))}_{int(round(drill * 1000))}"
        if name not in existing_vias and name not in [n for n, _ in via_stacks]:
            shapes = " ".join(f"(shape (circle {l} {u(via_dia(d, drill))}))" for l in layers)
            existing_vias[name] = f"    (padstack {q(name)} {shapes} (attach off))"
        wiring.append(f"    (via {q(name)} {u(x)} {u(-y)} (net {q(val(v, 'net'))}) (type protect))")

    keepouts = []
    for z in kids(board, "zone"):
        if kid(z, "keepout") is None:
            continue
        ko = kid(z, "keepout")
        if val(ko, "tracks") != "not_allowed":
            continue
        zl = kid(z, "layers") or kid(z, "layer")
        zlayers = [l for l in zl[1:] if l in layers] if zl else []
        if any(l in ("*.Cu", "F&B.Cu") for l in (zl[1:] if zl else [])):
            zlayers = layers
        pts = kid(kid(z, "polygon"), "pts")
        coords = []
        for xy in kids(pts, "xy"):
            coords += [u(float(xy[1])), u(-float(xy[2]))]
        for l in zlayers:
            keepouts.append(f"    (keepout (polygon {l} 0 {' '.join(coords)}))")

    # copper drawn inside footprints (net-tie bridges, printed antennas) has no net: keep tracks off it
    for fp in kids(board, "footprint"):
        fx, fy, frot = footprint_place(fp)
        for g in fp[1:]:
            if not (isinstance(g, list) and g[0] == "fp_poly" and str(val(g, "layer", "")) in layers):
                continue
            coords = []
            for xy in kids(kid(g, "pts"), "xy"):
                x, y = rot(float(xy[1]), float(xy[2]), frot)
                coords += [u(fx + x), u(-(fy + y))]
            keepouts.append(f"    (keepout (polygon {val(g, 'layer')} 0 {' '.join(coords)}))")

    route_poly = inset(poly, args.edge_clearance - args.clearance)
    bpts = " ".join(f"{u(x)} {u(-y)}" for x, y in route_poly)
    out = []
    out.append(f"(pcb {q(args.board)}")
    out.append('  (parser (string_quote ") (space_in_quoted_tokens on) (host_cad "KiCad") (host_version "10"))')
    out.append("  (resolution um 10)\n  (unit um)\n  (structure")
    for i, l in enumerate(layers):
        kind = "power" if l in planes else "signal"
        out.append(f"    (layer {l} (type {kind}) (property (index {i})))")
    out.append(f"    (boundary (path pcb 0 {bpts} {u(route_poly[0][0])} {u(-route_poly[0][1])}))")
    for l, net in planes.items():
        out.append(f"    (plane {q(net)} (polygon {l} 0 {bpts}))")
    out += keepouts
    out.append(f"    (via {' '.join(q(n) for n, _ in via_stacks)})")
    out.append(f"    (rule (width {u(args.width)}) (clearance {u(args.clearance)}) "
               f"(clearance {u(args.clearance)} (type default_smd)) (clearance {u(args.clearance)} (type smd_smd)))")
    out.append("  )\n  (placement")
    out += placements
    out.append("  )\n  (library")
    out += images
    for body, name in padstacks.items():
        out.append(f"    (padstack {q(name)} {body} (attach off))")
    out += [s for _, s in via_stacks]
    out += list(existing_vias.values())
    out.append("  )\n  (network")
    routed = [n for n in sorted(netpins) if n not in args.skip_net and len(netpins[n]) > 0]
    for net in routed:
        out.append(f"    (net {q(net)} (pins {' '.join(netpins[net])}))")
    net_width = {n: float(w) for n, w in (s.rsplit("=", 1) for s in args.net_width)}
    unknown = set(net_width) - set(routed)
    if unknown:
        raise SystemExit(f"--net-width names nets not on the board: {sorted(unknown)}")
    classes = {}
    for net in routed:
        classes.setdefault(net_width.get(net, args.width), []).append(net)
    for i, (width, nets) in enumerate(sorted(classes.items())):
        name = "default" if width == args.width else f"w{int(round(width * 1000))}"
        out.append(f"    (class {name} {' '.join(q(n) for n in nets)}")
        out.append(f"      (circuit (use_via {' '.join(q(n) for n, _ in via_stacks)}))")
        out.append(f"      (rule (width {u(width)}) (clearance {u(args.clearance)})))")
    out.append("  )\n  (wiring")
    out += wiring
    out.append("  )\n)")
    open(args.out, "w").write("\n".join(out) + "\n")
    print(f"wrote {args.out}: {len(placements)} parts, {len(padstacks)} pad stacks, {len(routed)} nets, "
          f"{len(wiring)} fixed tracks and vias, {len(keepouts)} keepouts, planes {planes or 'none'}")


if __name__ == "__main__":
    main()
