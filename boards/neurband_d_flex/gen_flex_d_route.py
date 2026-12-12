"""gen_flex_d_route.py - works out the rule areas and the explicit tracks of the rev D flex body.

Why explicit tracks. The 34 analog lines run as two ordered bundles for up to 170 mm, and each line has to
leave its bundle at a fixed place. The autorouter cannot keep that order, so these tracks are placed by
position (kicad_edit add). The geometry is derived here and written as kicad_edit op lists to build/flex_d/.

Scheme (KiCad x = 20 + d, y = 60 + Y, seen from the skin face):
  B.Cu  the tail contacts and every long line. Two analog bundles: behind the bias pads (pods 9 to 16)
        and between the bias and N rows (pods 1 to 8). The digital lines run between the P and bias rows.
  F.Cu  the skin pads and the short stub from each via to its pad.
  In1   analog ground under the analog bundles, digital ground under the digital lane (pours).
  In2   the bias line.
Each analog line leaves the bottom of its bundle inside its own pod, drops through one via and reaches its
pad on F.Cu. No via lies in the tail, in a bend, in a hinge link or in a strap link.
"""
import json
from pathlib import Path

import flex_d_params as P

OUT = Path(__file__).resolve().parent.parent.parent / "build" / "flex_d"
X0, Y0 = P.X0, P.Y0
XS = X0 + P.FAN_START
nets = P.tail_nets()
ops = {"tail": [], "emg_a": [], "emg_b": [], "misc": []}


def r(v):
    return round(v, 3)


def trk(bucket, net, pts, layer="B.Cu", w=0.1):
    for a, b in zip(pts, pts[1:]):
        if abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6:
            continue
        ops[bucket].append({"track": {"from": [r(a[0]), r(a[1])], "to": [r(b[0]), r(b[1])], "width": w, "layer": layer, "net": net}})


def via(bucket, net, x, y):
    assert x - P.VIA_D / 2 >= X0 + P.NO_VIA_END - 1e-6, (net, x)
    ops[bucket].append({"via": {"at": [r(x), r(y)], "size": P.VIA_D, "drill": P.VIA_DRILL, "net": net}})


def pad_end(pin):
    return X0 + (P.ODD_ROW[1] if pin % 2 else P.EVEN_ROW[1]) - 0.05


def ytail(pin):
    return Y0 + P.pin_y(pin)


def lead(pin, yt):
    """Pad, straight run to the fan start, 45 degree fan to the lane height yt."""
    y = ytail(pin)
    return [(pad_end(pin), y), (XS, y), (XS + (y - yt), yt)]


def px(n):
    return X0 + P.pod_d(n)


ROW = {k: Y0 + v for k, v in P.ROW_Y.items()}
# lane heights
def y_lane_b(pin):      # pins 18 (top) to 2 (bottom), pods 1 to 8, with ground pin 10 inside
    return 58.9 + 0.2 * (18 - pin)


def y_band(pin):        # pins 37 (top) to 21 (bottom), pods 9 to 16, with ground pin 29 inside
    return 53.9 + 0.2 * (37 - pin)


YV_B, YV_BAND, DXV = 62.95, 57.95, 2.8
pins_of = {}
for pin, net in nets.items():
    if net and net.startswith("CH"):
        pins_of[net] = pin

for n in range(1, 17):
    x = px(n)
    pp, pn = pins_of[f"CH{n}_P"], pins_of[f"CH{n}_N"]
    if n <= 8:
        ylane, yv, b = y_lane_b, YV_B, "emg_a"
    else:
        ylane, yv, b = y_band, YV_BAND, "emg_b"
    for pin, sx in ((pp, -1), (pn, 1)):
        yl = ylane(pin)
        xv = x + sx * DXV
        trk(b, nets[pin], lead(pin, yl) + [(xv - (yv - yl), yl), (xv, yv)])
        via(b, nets[pin], xv, yv)
    if n <= 8:
        trk(b, f"CH{n}_P", [(x - DXV, yv), (x - 3.6, yv - 0.8), (x - 3.6, 47.4), (x - 2.6, 46.4)], "F.Cu")
        trk(b, f"CH{n}_N", [(x + DXV, yv), (x + 2.3, 63.9)], "F.Cu")
    else:
        trk(b, f"CH{n}_P", [(x - DXV, yv), (x - 3.6, yv - 0.8), (x - 3.6, 47.4), (x - 2.6, 46.4)], "F.Cu")
        trk(b, f"CH{n}_N", [(x + DXV, yv), (x + DXV, 63.6), (x + 2.4, 64.2)], "F.Cu")

m = "misc"
# guard grounds inside the bundles: they end at a via in the pod where they reach the bottom of the bundle
x5, x13 = px(5), px(13)
trk(m, "AGND", lead(10, y_lane_b(10)) + [(x5 - 3.2 - (63.7 - y_lane_b(10)), y_lane_b(10)), (x5 - 3.2, 63.7)])
via(m, "AGND", x5 - 3.2, 63.7)
trk(m, "AGND", lead(29, y_band(29)) + [(x13 - 3.2 - (58.75 - y_band(29)), y_band(29)), (x13 - 3.2, 58.75)])
via(m, "AGND", x13 - 3.2, 58.75)
# grounds and bias that end behind the bends
trk(m, "AGND", lead(1, 62.7) + [(41.3, 62.7)]); via(m, "AGND", 41.3, 62.7)
trk(m, "AGND", lead(19, 58.35) + [(41.5, 58.35)]); via(m, "AGND", 41.5, 58.35)
trk(m, "AGND", lead(39, 53.7) + [(43.4, 53.7), (44.0, 53.1)]); via(m, "AGND", 44.0, 53.1)
trk(m, "AGND", [(pad_end(38), ytail(38)), (XS - 0.3, ytail(38)), (XS, ytail(39))])
trk(m, "BIAS", lead(20, 57.65) + [(42.3, 57.65)]); via(m, "BIAS", 42.3, 57.65)
trk(m, "BIAS", [(42.3, 57.65), (42.3, 55.5), (45.2, 55.5), (47.65, 53.05), (px(16) + DXV, 53.05)], "In2.Cu", 0.15)
for n in range(1, 17):
    via(m, "BIAS", px(n) + DXV, 53.05)
    trk(m, "BIAS", [(px(n) + DXV, 53.05), (px(n) + 2.3, 53.6)], "F.Cu", 0.15)
# supplies and digital ground that change layer behind the bends
trk(m, "VLED", lead(42, 52.35) + [(42.3, 52.35)]); via(m, "VLED", 42.3, 52.35)
trk(m, "VDD_POD", lead(41, 52.8) + [(41.65, 52.8)]); via(m, "VDD_POD", 41.65, 52.8)
trk(m, "DGND", lead(40, 53.25) + [(41.0, 53.25)]); via(m, "DGND", 41.0, 53.25)
trk(m, "DGND", lead(58, 48.6) + [(41.2, 48.6)]); via(m, "DGND", 41.2, 48.6)
# digital lane on B.Cu under the module: pins 57 (top) to 43 (bottom)
X_TRUNK_END = px(8) + 2.9
for k, pin in enumerate(range(57, 42, -1)):
    yt = 49.1 + 0.2 * k
    trk("tail", nets[pin], lead(pin, yt) + [(X_TRUNK_END, yt)])


def zone(name, x0, y0, x1, y1, vias=True, copper=False):
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return {"@type": "type.googleapis.com/kiapi.board.types.Zone", "type": "ZT_RULE_AREA",
            "layers": ["BL_F_Cu", "BL_In1_Cu", "BL_In2_Cu", "BL_B_Cu"], "name": name,
            "outline": {"polygons": [{"outline": {"closed": True, "nodes": [
                {"point": {"x_nm": str(int(round(x * 1e6))), "y_nm": str(int(round(y * 1e6)))}} for x, y in pts]}}]},
            "rule_area_settings": {"keepout_copper": copper, "keepout_vias": vias, "keepout_tracks": copper,
                                   "keepout_pads": False, "placement_source_type": "PRST_SHEET_NAME"}}


areas = [zone("No vias: tail and both bends (to 20.5 mm from the tip)", X0 - 0.5, 39.5, X0 + P.NO_VIA_END, 71.5)]
for a, b in P.HINGE_LINKS:
    areas.append(zone(f"No vias: hinge link between pods {a} and {b}", px(a) + 3.25, 39.5, px(b) - 3.25, 71.5))
for n in range(9, 16):
    areas.append(zone(f"No vias: strap link between pods {n} and {n + 1}", px(n) + 3.5, 39.5, px(n + 1) - 3.5, 71.5))
n0, n1, blend, _ = P.NOTCH
areas.append(zone("No copper: notch flat beyond the pad edge (antenna and clip clearance)",
                  X0 + P.POD1_D + n0 - blend, Y0 + P.NOTCH_COPPER_Y + 0.005, X0 + P.POD1_D + n1 + blend, 71.5, vias=True, copper=True))
json.dump([{"add": areas}], open(OUT / "ops_areas.json", "w"), separators=(",", ":"))
if __name__ == "__main__":
  for k, v in ops.items():
    json.dump([{"add": v}], open(OUT / f"ops_{k}.json", "w"), separators=(",", ":"))
    print(k, len(v), "items,", len(json.dumps(v, separators=(",", ":"))), "chars")
print("areas", len(areas), len(json.dumps(areas, separators=(",", ":"))))
