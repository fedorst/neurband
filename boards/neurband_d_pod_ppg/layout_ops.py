"""layout_ops.py - outline, placement, hand routing and pours of the pod 13 optical board (6.2 x 6.4 mm, 2 layers).

KiCad x = 103.1 + d and y = 89.0 + Y in the module frame of fit_proposal.json, seen from the skin (F side = skin side).
Board d -3.1 to +3.1, Y 11.0 to 17.4. Module centre d -0.80, Y 14.60, turned 180 degrees. Tab pads at d +2.40,
Y 13.70 to 16.90 in the flex land order 1 DGND, 2 VLED, 3 I2C_SDA, 4 I2C_SCL, 5 INT_PPG.

Hand routed: the module's tab-side pins and the tab pads cross (SDA, LDO_EN) and VLDO and INTB have to reach the
far side, so four nets change layer through vias placed by hand in the 1 mm strip between module and tab.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "neurband_d_pod_acc"))
from outline_ops import item, pt  # noqa: E402

OUT = HERE / "build"
OUT.mkdir(exist_ok=True)
W = 0.12


def X(d):
    return round(103.1 + d, 4)


def Yk(Y):
    return round(89.0 + Y, 4)


outline = [item("segment", start=pt(100, 100), end=pt(106.2, 100)), item("segment", start=pt(106.2, 100), end=pt(106.2, 106.4)),
           item("segment", start=pt(106.2, 106.4), end=pt(100, 106.4)), item("segment", start=pt(100, 106.4), end=pt(100, 100))]

place = [
    {"move": ["U1"], "to": [X(-0.80), Yk(14.60)], "rot": 180},
    {"move": ["J1"], "to": [X(2.40), Yk(15.30)], "rot": 0},
    {"move": ["C1"], "to": [101.75, 100.65], "rot": 0},
    {"move": ["C2"], "to": [103.6, 100.65], "rot": 180},
    {"move": ["C3"], "to": [100.42, 102.4], "rot": 90},
    {"move": ["C4"], "to": [100.42, 104.4], "rot": 270},
]

items = []


def trk(net, pts, layer="F.Cu", w=W):
    for a, b in zip(pts, pts[1:]):
        items.append({"track": {"from": [round(a[0], 4), round(a[1], 4)], "to": [round(b[0], 4), round(b[1], 4)],
                                "width": w, "layer": layer, "net": net}})


def via(net, p):
    items.append({"via": {"at": list(p), "size": 0.45, "drill": 0.2, "net": net}})


TAB_X = 103.25          # module pins 1-7 (tab side)
FAR_X = 101.35          # module pins 8-14 (far side)
PIN = {1: (TAB_X, 105.4), 2: (TAB_X, 104.8), 3: (TAB_X, 104.2), 4: (TAB_X, 103.6), 5: (TAB_X, 103.0),
       9: (FAR_X, 102.4), 10: (FAR_X, 103.0), 11: (FAR_X, 103.6), 12: (FAR_X, 104.2), 14: (FAR_X, 105.4)}
LAND = {n: (105.5, 102.7 + 0.8 * (n - 1)) for n in range(1, 6)}
EDGE_T = 103.58          # right edge of the tab-side module pads
EDGE_F = 101.02          # left edge of the far-side module pads

V = {"SDA_A": (103.95, 105.5), "SDA_B": (104.55, 104.3), "EN": (104.0, 104.2), "LDO": (103.95, 103.6),
     "VL": (104.6, 102.3), "C3": (100.47, 103.3), "C1": (100.75, 101.35), "GND1": (102.68, 101.25),
     "GND2": (105.5, 101.75), "GND3": (100.47, 105.4)}
NET = {"SDA_A": "I2C_SDA", "SDA_B": "I2C_SDA", "EN": "VLED", "LDO": "/VLDO", "VL": "VLED", "C3": "/VLDO", "C1": "VLED",
       "GND1": "DGND", "GND2": "DGND", "GND3": "DGND"}
for k, p in V.items():
    via(NET[k], p)

# I2C_SDA: pin 1 -> via -> B.Cu -> via beside land 3
trk("I2C_SDA", [PIN[1], (EDGE_T + 0.05, 105.4), V["SDA_A"]])
trk("I2C_SDA", [V["SDA_A"], (104.55, 104.9), V["SDA_B"]], "B.Cu")
trk("I2C_SDA", [V["SDA_B"], LAND[3]])
# I2C_SCL: straight on F.Cu
trk("I2C_SCL", [PIN[2], (104.85, 104.8), (105.1, 105.05), LAND[4]])
# INT_PPG: round the proximal end on F.Cu
trk("INT_PPG", [PIN[14], (FAR_X, 106.05), (105.1, 106.05), LAND[5]])
# VLED: pin 5 to land 2, down the strip to C2 and C1
trk("VLED", [PIN[5], (104.6, 103.0), (105.05, 103.45), LAND[2]], w=0.2)
trk("VLED", [(104.6, 103.0), V["VL"], (104.6, 100.9), (104.35, 100.65), (104.08, 100.65)], w=0.2)   # C2
trk("VLED", [V["VL"], (104.15, 101.75), (101.15, 101.75), V["C1"]], "B.Cu", 0.15)                       # C1 through B.Cu
trk("VLED", [V["C1"], (101.27, 100.83), (101.27, 100.65)], w=0.15)
# LDO_EN to VLED through B.Cu
trk("VLED", [PIN[3], V["EN"]])
trk("VLED", [V["EN"], (104.35, 103.85), (104.35, 102.55), V["VL"]], "B.Cu")
# VLDO: pin 4 -> via -> B.Cu under the module -> via -> C3
trk("/VLDO", [PIN[4], V["LDO"]])
trk("/VLDO", [V["LDO"], (100.42, 103.3), V["C3"]], "B.Cu", 0.15)
trk("/VLDO", [V["C3"], (100.42, 103.3), (100.42, 102.72)])
# VREF: pin 12 -> C4
trk("/VREF", [PIN[12], (100.42, 104.08)])
# ground on F.Cu: far-side pins 9-11 joined, C3 and C4 ground pads, land 1
trk("DGND", [PIN[9], PIN[10], PIN[11]], w=0.15)
trk("DGND", [(100.42, 102.08), (EDGE_F, 102.4)], w=0.15)
trk("DGND", [(100.42, 104.72), (100.42, 105.4), V["GND3"]], w=0.15)
trk("DGND", [LAND[1], V["GND2"]], w=0.15)
trk("DGND", [(102.23, 100.65), (103.12, 100.65)], w=0.15)   # C1 and C2 ground pads
trk("DGND", [(102.68, 100.65), V["GND1"]], w=0.15)


def zone(layer, name):
    pts = [(100.0, 100.0), (106.2, 100.0), (106.2, 106.4), (100.0, 106.4)]
    return {"@type": "type.googleapis.com/kiapi.board.types.Zone", "type": "ZT_COPPER", "layers": [layer], "name": name,
            "priority": 0, "outline": {"polygons": [{"outline": {"closed": True, "nodes": [
                {"point": {"x_nm": str(int(round(x * 1e6))), "y_nm": str(int(round(y * 1e6)))}} for x, y in pts]}}]},
            "copper_settings": {"net": {"name": "DGND"}, "connection": {"zone_connection": "ZCS_FULL"},
                                "clearance": {"value_nm": "100000"}, "min_thickness": {"value_nm": "100000"},
                                "island_mode": "ZIM_REMOVE"}}


zones = [zone("BL_F_Cu", "DGND pour, skin side"), zone("BL_B_Cu", "DGND pour, top side")]
ops = [{"add": outline}, {"netclass": {"name": "Default", "clearance": 0.1, "track_width": 0.12, "via_diameter": 0.45,
                                       "via_drill": 0.2}},
       {"import_netlist": {}}] + place + [{"add": items}, {"add": zones}, {"refill": {}}]
json.dump(ops, open(OUT / "ops_all.json", "w"), separators=(",", ":"))
print(len(json.dumps(ops)), "chars,", len(items), "items")
