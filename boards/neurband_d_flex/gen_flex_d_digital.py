"""gen_flex_d_digital.py - the digital side of the rev D flex: sensor bus, selects, supplies, optical tab.

Explicit tracks, as in gen_flex_d_route.py, because every line has a fixed order and a fixed tap place.
Layer use between the P row and the bias row (the digital lane), and in the distal margin:
  B.Cu  the tail lines as far as the place where each changes layer, the four pressure selects in the distal
        margin, the sensor lands and the short stub from each tap via to its land
  In2   the tapped lines as five rows (INT_POD, SCK, MOSI, MISO, VDD_POD) and the two accelerometer selects
  In1   digital ground pour, VDD_POD and the optical lines under the module, VLED in the distal margin
  F.Cu  only the five optical lines where they cross to the proximal edge between pods 8 and 9
Layer changes sit in the links between pods 1-2, 3-4 and 8-9, which are under the module and are not hinges.
Writes kicad_edit op lists to build/flex_d/.
"""
import json
from pathlib import Path

import flex_d_params as P
import gen_flex_d_route as R

OUT = R.OUT
ops = {"d1": [], "d2": [], "d3": []}
R.ops.update(ops)
trk, via, px, lead, nets = R.trk, R.via, R.px, R.lead, R.nets
PIN = {n: p for p, n in nets.items() if n and p >= 40}
YT, YB = 48.45, 52.45                      # via rows just above and below the B.Cu lane
ROW = {"INT_POD": 49.75, "SPI_SCK": 50.25, "SPI_MOSI": 50.75, "SPI_MISO": 51.3, "VDD_POD": 51.85}
LANE = {pin: 49.1 + 0.2 * k for k, pin in enumerate(range(57, 42, -1))}    # B.Cu lane heights by tail pin
x1, x3, x4, x8, x13 = px(1), px(3), px(4), px(8), px(13)

b = "d1"
# --- link 1-2: the three optical lines and ground pin 54 go up to In1, ground pin 43 and SCK, MOSI, MISO go down to In2
top12 = [(57, x1 + 3.5), (56, x1 + 4.15), (55, x1 + 4.8), (54, x1 + 5.45)]
for pin, xv in top12:
    yl = LANE[pin]
    trk(b, nets[pin], lead(pin, yl) + [(xv - (yl - YT), yl), (xv, YT)])
    via(b, nets[pin], xv, YT)
for (pin, xv), yr in zip(top12[:3], (49.6, 49.4, 49.2)):            # In1 rows of INT_PPG, SCL, SDA
    trk(b, nets[pin], [(xv, YT), (xv + (yr - YT), yr), (x8 + 3.5 + {57: 5 * 0.425 - 0.425, 56: 3 * 0.425, 55: 2 * 0.425}[pin], yr)], "In1.Cu")
bot12 = [(43, x1 + 3.5), (44, x1 + 4.15), (45, x1 + 4.8), (46, x1 + 5.45)]
for pin, xv in bot12:
    yl = LANE[pin]
    trk(b, nets[pin], lead(pin, yl) + [(xv - (YB - yl), yl), (xv, YB)])
    via(b, nets[pin], xv, YB)
for pin, xv in bot12[1:]:
    yr = ROW[nets[pin]]
    trk(b, nets[pin], [(xv, YB), (xv, yr), (px(16) + {44: -0.8, 45: 0.0, 46: 0.8}[pin], yr)], "In2.Cu")
# --- link 3-4: INT_POD and the two accelerometer selects go up to In2
top34 = [(53, x3 + 3.5), (52, x3 + 4.15), (51, x3 + 4.8)]
for pin, xv in top34:
    yl = LANE[pin]
    trk(b, nets[pin], lead(pin, yl) + [(xv - (yl - YT), yl), (xv, YT)])
    via(b, nets[pin], xv, YT)
trk(b, "INT_POD", [(x3 + 3.5, YT), (x3 + 3.5 + (ROW["INT_POD"] - YT), ROW["INT_POD"]), (px(16) + 1.6, ROW["INT_POD"])], "In2.Cu")
A_ROW = {"CS_ACC2": 41.1, "CS_ACC1": 41.5}
A_POD = {"CS_ACC1": 11, "CS_ACC2": 15}
for pin, xv in top34[1:]:
    n = nets[pin]
    xp = px(A_POD[n])
    trk(b, n, [(xv, YT), (xv, A_ROW[n]), (xp - 3.75, A_ROW[n]), (xp - 3.75, 48.2), (xp - 3.0, 48.2)], "In2.Cu")
    via(b, n, xp - 3.0, 48.2)
    trk(b, n, [(xp - 3.0, 48.2), (xp - 2.5, 48.7), (xp - 1.6, 48.7), (xp - 1.6, 50.3)])
# --- link 4-5: the four pressure selects turn up to the distal margin on B.Cu and come down beside their pod
P_ROW = {"CS_PRESS4": 41.0, "CS_PRESS3": 41.2, "CS_PRESS2": 41.4, "CS_PRESS1": 41.6}
P_POD = {"CS_PRESS1": 10, "CS_PRESS2": 12, "CS_PRESS3": 14, "CS_PRESS4": 16}
for k, pin in enumerate((50, 49, 48, 47)):
    n = nets[pin]
    xu, xp = x4 + 4.1 + 0.2 * k, px(P_POD[n])
    trk(b, n, lead(pin, LANE[pin]) + [(xu, LANE[pin]), (xu, P_ROW[n]), (xp - 3.75, P_ROW[n]), (xp - 3.75, 48.7), (xp - 1.6, 48.7), (xp - 1.6, 50.3)])

b = "d2"
# --- supplies under the module on In1
trk(b, "VDD_POD", [(41.65, 52.8), (42.0, 53.15), (43.0, 53.15), (43.6, 52.55), (44.25, 51.9), (x3 + 2.95, 51.9), (x3 + 3.5, YB)], "In1.Cu", 0.2)
via(b, "VDD_POD", x3 + 3.5, YB)
trk(b, "VDD_POD", [(x3 + 3.5, YB), (x3 + 4.1, ROW["VDD_POD"]), (px(16) + 2.4, ROW["VDD_POD"])], "In2.Cu", 0.15)
C = [x8 + 3.5 + 0.425 * k for k in range(5)]         # five columns of the optical crossing in link 8-9
trk(b, "VLED", [(42.3, 52.35), (42.3, 42.6), (43.4, 41.5), (C[1], 41.5)], "In1.Cu", 0.4)
trk(b, "VLED", [(C[1], 41.5), (C[1], 48.3)], "In1.Cu", 0.1)
# --- taps at the six SPI pods
TAPS = [("INT_POD", 1.6), ("SPI_SCK", -0.8), ("SPI_MOSI", 0.0), ("SPI_MISO", 0.8), ("VDD_POD", 2.4)]
for n in (10, 11, 12, 14, 15, 16):
    x = px(n)
    for net, dx in TAPS:
        via(b, net, x + dx, ROW[net])
        yl = 50.5
        if abs(ROW[net] - yl) > 0.45:
            trk(b, net, [(x + dx, ROW[net]), (x + dx, yl - 0.3 if ROW[net] < yl else yl + 0.3)], "B.Cu", 0.2)
    via(b, "DGND", x - 2.4, 49.25)
    trk(b, "DGND", [(x - 2.4, 49.25), (x - 2.4, 50.2)], "B.Cu", 0.2)

trk(b, "DGND", lead(40, 53.25) + [(41.0, 53.25)])      # ground pins 40 and 58 keep their vias behind the bends
trk(b, "DGND", lead(58, 48.6) + [(41.2, 48.6)])

# Ground pin 43's via lands in a sliver of the In1 pour that VDD_POD and the SCK via cut off. This F.Cu link ties it
# to ground pin 54's via, which is in the main pour.
trk(b, "DGND", [(x1 + 3.5, YB), (x1 + 3.0, YB - 0.5), (x1 + 3.0, 47.6), (x1 + 5.45, 47.6), (x1 + 5.45, YT)], "F.Cu", 0.15)

b = "d3"
# --- optical crossing in link 8-9: In1 up to the top vias, F.Cu down across the analog bundles, B.Cu along the proximal edge
order = ["DGND", "VLED", "I2C_SDA", "I2C_SCL", "INT_PPG"]
ytop = [47.5, 48.3, 47.5, 48.3, 47.5]
ybot = [69.9 - 0.6 * k for k in range(5)]
yrow = [70.05, 69.675, 69.4, 69.2, 69.0]
wide = [0.25, 0.25, 0.1, 0.1, 0.1]
for k, n in enumerate(order):
    via(b, n, C[k], ytop[k])
    via(b, n, C[k], ybot[k])
    if wide[k] > 0.1:
        trk(b, n, [(C[k], ytop[k]), (C[k], 49.3)], "F.Cu", 0.1)
        trk(b, n, [(C[k], 49.3), (C[k], ybot[k] - 1.6)], "F.Cu", wide[k])
        trk(b, n, [(C[k], ybot[k] - 1.6), (C[k], ybot[k])], "F.Cu", 0.1)
    else:
        trk(b, n, [(C[k], ytop[k]), (C[k], ybot[k])], "F.Cu", 0.1)
for n, yr in (("I2C_SDA", 49.2), ("I2C_SCL", 49.4), ("INT_PPG", 49.6)):
    k = order.index(n)
    trk(b, n, [(C[k], yr), (C[k], ytop[k])], "In1.Cu")
# along the proximal edge to the tab, then up the tab on B.Cu
T = P.PPG_TAB
xl = x13 + T["land_d"]
gut = {"VLED": xl + 0.65, "I2C_SDA": xl + 0.9, "I2C_SCL": xl + 1.1, "INT_PPG": xl + 1.3}
land_y = {n: P.Y0 + y for n, y in T["lands"]}
for k, n in enumerate(order):
    w = wide[k]
    start = [(C[k], ybot[k]), (C[k] + (yrow[k] - ybot[k]), yrow[k])]
    if n == "DGND":
        trk(b, n, start + [(xl, yrow[k])], "B.Cu", w)
        trk(b, n, [(xl, yrow[k]), (xl, land_y[n])], "B.Cu", 0.25)
    else:
        w2 = 0.2 if n == "VLED" else 0.1
        trk(b, n, start + [(gut[n] - 1.0, yrow[k])], "B.Cu", w)
        trk(b, n, [(gut[n] - 1.0, yrow[k]), (gut[n], yrow[k]), (gut[n], land_y[n]), (xl + 0.2, land_y[n])], "B.Cu", w2)

for k in ("d1", "d2", "d3"):
    json.dump([{"add": R.ops[k]}], open(OUT / f"ops_{k}.json", "w"), separators=(",", ":"))
    print(k, len(R.ops[k]), "items,", len(json.dumps(R.ops[k], separators=(",", ":"))), "chars")

# outline with the tab
from shapely.geometry import box
from shapely.ops import unary_union
import gen_flex_d_board as B
body = B.outline()
d0, d1 = P.pod_d(13) + T["d"][0], P.pod_d(13) + T["d"][1]
tab = box(d0, T["y_root"] - 1.0, d1, T["y_end"]).buffer(-0.4).buffer(0.4, quad_segs=4)
shape = unary_union([body, tab]).buffer(0.3, quad_segs=4).buffer(-0.3, quad_segs=4).simplify(0.003)
pts = list(shape.exterior.coords)[:-1]
nodes = [{"point": {"x_nm": str(int(round((P.X0 + x) * 1000)) * 1000), "y_nm": str(int(round((P.Y0 + y) * 1000)) * 1000)}} for x, y in pts]
json.dump(nodes, open(OUT / "outline_nodes.json", "w"), separators=(",", ":"))
print("outline nodes", len(nodes), "bounds", [round(v, 2) for v in shape.bounds])
