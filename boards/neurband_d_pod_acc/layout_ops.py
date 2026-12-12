"""layout_ops.py - placement, hand routing and pours of the pod accelerometer board (7.0 x 3.3 mm, 4 layers).

Writes build/ops_layout.json for kicad_edit. The board is hand routed because every via has to sit
beside the land row: the lands fill the middle 0.9 mm of the 3.3 mm board on B.Cu, so vias live in a
strip above the row (y < 100.98) and a strip below it (y > 102.33). SPI_MISO and SPI_MOSI cross on
In2.Cu. In1.Cu and the rest of B.Cu are DGND.

Board frame: outline (100, 100) to (107, 103.3). Land n of J1 sits at x = 103.5 + (n - 4) * 0.8, y = 101.65.
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent / "build"
OUT.mkdir(exist_ok=True)
W = 0.12
VIA = (0.45, 0.2)

place = [
    {"move": ["U1"], "to": [101.75, 101.65], "rot": 0},
    {"move": ["J1"], "to": [103.5, 101.65], "rot": 0},
    {"move": ["C1"], "to": [103.4, 101.25], "rot": 270},
    {"move": ["R1"], "to": [104.5, 100.85], "rot": 270},
    {"move": ["Q1"], "to": [105.7, 100.75], "rot": 0},
    {"move": ["C3"], "to": [105.95, 102.6], "rot": 0},
]

items = []


def trk(net, pts, layer="F.Cu", w=W):
    for a, b in zip(pts, pts[1:]):
        items.append({"track": {"from": [round(a[0], 4), round(a[1], 4)], "to": [round(b[0], 4), round(b[1], 4)],
                                "width": w, "layer": layer, "net": net}})


def via(net, x, y):
    items.append({"via": {"at": [x, y], "size": VIA[0], "drill": VIA[1], "net": net}})


# U1 pads (rot 0 at 101.75, 101.65)
P1, P2, P3, P4 = (100.9875, 100.9), (100.9875, 101.4), (100.9875, 101.9), (100.9875, 102.4)
P6, P7, P8, P9, P10, P12 = (102.0, 102.4125), (102.5125, 102.4), (102.5125, 101.9), (102.5125, 101.4), (102.5125, 100.9), (101.5, 100.8875)
LAND = {n: (103.5 + (n - 4) * 0.8, 101.65) for n in range(1, 8)}

# vias
V = {"SCK": (100.45, 100.75), "CS": (100.45, 101.4), "MISO": (100.45, 102.05), "MOSI": (100.45, 102.7),
     "MOSI2": (103.05, 102.65), "GND": (103.65, 102.8), "MISO2": (104.25, 102.8), "VDD2": (104.85, 102.8),
     "VDD": (103.95, 100.75), "INT": (106.55, 101.35), "GND2": (106.5, 101.95)}
NET = {"SCK": "SPI_SCK", "CS": "CS", "MISO": "SPI_MISO", "MOSI": "SPI_MOSI", "MOSI2": "SPI_MOSI", "GND": "DGND",
       "MISO2": "SPI_MISO", "VDD2": "VDD_POD", "VDD": "VDD_POD", "INT": "INT_POD", "GND2": "DGND"}
for k, (x, y) in V.items():
    via(NET[k], x, y)

# F.Cu: SPI pins to the left via column
trk("SPI_SCK", [P1, (100.6, 100.9), V["SCK"]])
trk("CS", [P2, V["CS"]])
trk("SPI_MISO", [P3, (100.6, 101.9), V["MISO"]])
trk("SPI_MOSI", [P4, (100.75, 102.4), V["MOSI"]])
# B.Cu: SCK and CS over the top of the land row, short stubs elsewhere
trk("SPI_SCK", [V["SCK"], (100.65, 100.55), (102.55, 100.55), (102.7, 100.7), LAND[3]], "B.Cu")
trk("CS", [V["CS"], (100.75, 101.03), (101.72, 101.03), (101.9, 101.21), LAND[2]], "B.Cu")
trk("SPI_MOSI", [V["MOSI2"], (103.5, 102.2), LAND[4]], "B.Cu")   # via raised so the B.Cu pour passes under it to land 1
trk("SPI_MISO", [V["MISO2"], (104.3, 102.5), LAND[5]], "B.Cu")
trk("VDD_POD", [V["VDD2"], (105.65, 102.8), (105.9, 102.55), LAND[7]], "B.Cu")
trk("INT_POD", [V["INT"], (106.25, 100.95), (105.3, 100.95), (105.1, 101.15), LAND[6]], "B.Cu")
# In2.Cu: MISO and MOSI cross under the land row, VDD from the land 7 via to the decoupler
trk("SPI_MISO", [V["MISO"], (100.65, 102.25), (104.0, 102.25), (104.25, 102.5), V["MISO2"]], "In2.Cu")
trk("SPI_MOSI", [V["MOSI"], (100.55, 102.8), (102.9, 102.8), V["MOSI2"]], "In2.Cu")
trk("VDD_POD", [V["VDD"], (104.6, 101.4), (104.6, 102.1), (104.85, 102.35), V["VDD2"]], "In2.Cu", 0.2)
# F.Cu: supply, ground and interrupt
trk("VDD_POD", [P10, P9])
trk("VDD_POD", [P10, (102.75, 100.93), (103.4, 100.93), V["VDD"]], w=0.2)
trk("VDD_POD", [(105.47, 102.6), V["VDD2"]], w=0.2)
trk("DGND", [P6, P7, P8])
trk("DGND", [P8, (102.8, 101.9), (103.13, 101.57), (103.4, 101.57)], w=0.15)
trk("DGND", [(103.4, 101.57), (103.4, 101.8), (103.65, 102.05), V["GND"]], w=0.15)
trk("DGND", [(104.5, 101.17), (104.2, 101.47), (103.4, 101.57)], w=0.15)
trk("DGND", [(104.5, 101.17), (105.35, 100.975)], w=0.15)
trk("DGND", [(106.43, 102.6), V["GND2"]], w=0.15)
trk("ACC_INT1", [P12, (101.5, 100.35), (104.3, 100.35), (104.5, 100.53), (105.35, 100.53)])
trk("INT_POD", [(106.05, 100.75), (106.3, 101.1), V["INT"]])


def zone(net, layer, name):
    pts = [(100.0, 100.0), (107.0, 100.0), (107.0, 103.3), (100.0, 103.3)]
    return {"@type": "type.googleapis.com/kiapi.board.types.Zone", "type": "ZT_COPPER", "layers": [layer], "name": name,
            "priority": 0,
            "outline": {"polygons": [{"outline": {"closed": True, "nodes": [
                {"point": {"x_nm": str(int(round(x * 1e6))), "y_nm": str(int(round(y * 1e6)))}} for x, y in pts]}}]},
            "copper_settings": {"net": {"name": net}, "connection": {"zone_connection": "ZCS_FULL"}, "clearance": {"value_nm": "100000"},
                                "min_thickness": {"value_nm": "100000"}, "island_mode": "ZIM_REMOVE"}}


zones = [zone("DGND", "BL_In1_Cu", "DGND plane"), zone("DGND", "BL_B_Cu", "DGND pour under the land row")]

json.dump([{"import_netlist": {}}] + place, open(OUT / "ops_place.json", "w"))
json.dump([{"add": items}], open(OUT / "ops_route.json", "w"), separators=(",", ":"))
json.dump([{"add": zones}, {"refill": {}}], open(OUT / "ops_zones.json", "w"), separators=(",", ":"))
print(len(items), "items")
