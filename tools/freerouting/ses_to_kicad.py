#!/usr/bin/env python3
"""Add the tracks and vias of a Freerouting session (.ses) to a KiCad 10 board (.kicad_pcb).

Only new copper is added. A session piece that lies along an existing track of the same net and
layer, or a via at an existing via of the same net (within 2 um), is skipped, so tracks fixed
before routing stay exactly as they were. New track pieces and vias that connect to nothing at
one end are dropped; vias on a --plane-net count as connected through the plane. New tracks
narrower than --min-width are listed, because Freerouting narrows tracks between close pins. Via sizes come from the padstack names that kicad_to_dsn.py writes
(Via_<diameter um>_<drill um>).

Close the board in every KiCad that has it open before writing (Backplane: kicad_ipc
CloseDocument), then open it again so KiCad reads the new copper.

Usage:
  ses_to_kicad.py BOARD.kicad_pcb SESSION.ses --plane-net GND           # report what would be added
  ses_to_kicad.py BOARD.kicad_pcb SESSION.ses --plane-net GND --write   # append it to the board file
  (--backup PATH sets where the board is copied first; the default is /tmp/<board>.pre_ses)
"""
import argparse
import math
import os
import re
import shutil
import sys
import tempfile
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_to_dsn import parse, kids, kid, val, rot, footprint_place, pad_outline, hull, rounded, copper_layers  # noqa: E402


def session_scale(ses):
    routes = kid(ses, "routes")
    res = kid(routes, "resolution") if routes is not None else None
    unit, per = (res[1], float(res[2])) if res is not None else ("um", 1.0)
    to_mm = {"um": 0.001, "mm": 1.0, "mil": 0.0254, "inch": 25.4}[unit]
    return to_mm / per


def read_session(path):
    ses = parse(open(path).read())
    k = session_scale(ses)
    routes = kid(ses, "routes")
    wires, vias = [], []
    for net in kids(kid(routes, "network_out"), "net"):
        name = net[1]
        for w in kids(net, "wire"):
            p = kid(w, "path")
            layer, width = p[1], float(p[2]) * k
            pts = [(float(p[i]) * k, -float(p[i + 1]) * k) for i in range(3, len(p) - 1, 2)]
            for a, b in zip(pts, pts[1:]):
                wires.append((name, layer, width, a, b))
        for v in kids(net, "via"):
            m = re.match(r"Via_(\d+)_(\d+)", v[1])
            if not m:
                raise SystemExit(f"unknown via padstack {v[1]}")
            vias.append((name, float(v[2]) * k, -float(v[3]) * k,
                         int(m.group(1)) / 1000, int(m.group(2)) / 1000))
    return wires, vias


TOL = 0.002  # mm


def board_copper(board):
    segs, vias = [], []
    for s in kids(board, "segment"):
        a = tuple(float(c) for c in kid(s, "start")[1:3])
        b = tuple(float(c) for c in kid(s, "end")[1:3])
        segs.append((val(s, "net"), val(s, "layer"), a, b))
    for v in kids(board, "via"):
        vias.append((val(v, "net"), tuple(float(c) for c in kid(v, "at")[1:3])))
    return segs, vias


def point_on_segment(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    ll = dx * dx + dy * dy
    t = 0.0 if ll == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ll))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy) <= TOL


def covered(net, layer, a, b, segs):
    """True when the session segment a-b lies along an existing track of the same net and layer.
    Freerouting splits a fixed track where a new one joins it, so the pieces must match too."""
    return any(n == net and l == layer and point_on_segment(a, s, e) and point_on_segment(b, s, e)
               for n, l, s, e in segs)


def board_pads(board):
    """Every pad as (net, layers, centre, polygon or None, radius) in board coordinates."""
    cu = copper_layers(board)
    pads = []
    for fp in kids(board, "footprint"):
        fx, fy, frot = footprint_place(fp)
        for pad in kids(fp, "pad"):
            spec = kid(pad, "layers")[1:]
            layers = set(cu) if any(l in ("*.Cu", "F&B.Cu") for l in spec) else {l for l in spec if l in cu}
            at = kid(pad, "at")
            px, py = float(at[1]), float(at[2])
            prot = float(at[3]) if len(at) > 3 else 0.0
            ax, ay = rot(px, py, frot)
            c = (fx + ax, fy + ay)
            ol = pad_outline(pad)
            if ol is None:
                pads.append((val(pad, "net"), layers, c, None, float(kid(pad, "size")[1]) / 2))
            else:
                poly = [(c[0] + x, c[1] + y) for x, y in (rot(qx, qy, prot) for qx, qy in hull(rounded(*ol)))]
                pads.append((val(pad, "net"), layers, c, poly, 0.0))
    return pads


def inside(p, poly):
    n, s = len(poly), 0
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        s += 1 if (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) > 0 else -1
    return abs(s) == n


def prune(new_segs, new_vias, old_segs, old_vias, pads, plane_nets):
    """Drop new track pieces and vias that connect to nothing at one end, until none are left."""
    def end_ok(net, layer, p, me, segs, vias):
        for n, ls, c, poly, r in pads:
            if n == net and layer in ls and (math.dist(p, c) <= r + TOL if poly is None else inside(p, poly)):
                return True
        for n, c, size in vias:
            if n == net and math.dist(p, c) <= size / 2 + TOL:
                return True
        for i, (n, l, a, b) in enumerate(segs):
            if i != me and n == net and l == layer and point_on_segment(p, a, b):
                return True
        return False

    while True:
        segs = [(n, l, a, b) for n, l, w, a, b in new_segs] + old_segs
        vias = [(n, (x, y), size) for n, x, y, size, d in new_vias] + [(n, c, 0.0) for n, c in old_vias]
        keep_s = [s for i, s in enumerate(new_segs)
                  if end_ok(s[0], s[1], s[3], i, segs, vias) and end_ok(s[0], s[1], s[4], i, segs, vias)]
        keep_v = []
        for v in new_vias:
            net, x, y, size, d = v
            hits = {l for n, l, a, b in segs if n == net and point_on_segment((x, y), a, b)}
            hits |= {l for n, ls, c, poly, r in pads for l in ls
                     if n == net and (math.dist((x, y), c) <= r + size / 2 if poly is None else inside((x, y), poly))}
            if len(hits) >= 2 or (net in plane_nets and hits):
                keep_v.append(v)
        if len(keep_s) == len(new_segs) and len(keep_v) == len(new_vias):
            return keep_s, keep_v
        new_segs, new_vias = keep_s, keep_v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("board")
    ap.add_argument("session")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--plane-net", action="append", default=[],
                    help="net poured as a plane, whose vias count as connected (e.g. GND)")
    ap.add_argument("--min-width", type=float, default=0.1, help="report new tracks narrower than this")
    ap.add_argument("--backup", default=None, help="where to copy the board before writing "
                    "(default: /tmp/<board name>.pre_ses)")
    args = ap.parse_args()

    text = open(args.board).read()
    board = parse(text)
    have_segs, have_vias = board_copper(board)
    wires, vias = read_session(args.session)

    new_segs = [w for w in wires if math.dist(w[3], w[4]) >= 1e-4 and not covered(w[0], w[1], w[3], w[4], have_segs)]
    new_vias = [v for v in vias if not any(n == v[0] and math.dist(c, (v[1], v[2])) <= TOL for n, c in have_vias)]
    n_s, n_v = len(new_segs), len(new_vias)
    new_segs, new_vias = prune(new_segs, new_vias, have_segs, have_vias, board_pads(board), set(args.plane_net))
    narrow = [w for w in new_segs if w[2] < args.min_width - 1e-6]
    blocks = []
    for net, layer, width, a, b in new_segs:
        blocks.append(f'\t(segment\n\t\t(start {a[0]:.4f} {a[1]:.4f})\n\t\t(end {b[0]:.4f} {b[1]:.4f})\n'
                      f'\t\t(width {width:.4f})\n\t\t(layer "{layer}")\n\t\t(net "{net}")\n'
                      f'\t\t(uuid "{uuid.uuid4()}")\n\t)')
    for net, x, y, size, drill in new_vias:
        blocks.append(f'\t(via\n\t\t(at {x:.4f} {y:.4f})\n\t\t(size {size:.4f})\n\t\t(drill {drill:.4f})\n'
                      f'\t\t(layers "F.Cu" "B.Cu")\n\t\t(net "{net}")\n\t\t(uuid "{uuid.uuid4()}")\n\t)')
    print(f"session: {len(wires)} track segments, {len(vias)} vias; new: {n_s} segments, {n_v} vias; "
          f"after removing dangling copper: {len(new_segs)} segments, {len(new_vias)} vias")
    for net, layer, width, a, b in narrow:
        print(f"  narrower than {args.min_width} mm: {net} on {layer}, {width:.3f} mm at {a[0]:.3f},{a[1]:.3f}")
    if not args.write:
        return
    end = text.rstrip().rfind(")")
    backup = args.backup or os.path.join(tempfile.gettempdir(), os.path.basename(args.board) + ".pre_ses")
    shutil.copyfile(args.board, backup)
    open(args.board, "w").write(text[:end].rstrip("\n") + "\n" + "\n".join(blocks) + "\n)\n")
    print(f"wrote {args.board} (backup {backup})")


if __name__ == "__main__":
    main()
