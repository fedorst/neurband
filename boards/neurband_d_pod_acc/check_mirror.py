"""check_mirror.py - checks that each pod sensor board's pads land on the flex lands with the right nets.

Run from the repo root:  python3 boards/neurband_d_pod_acc/check_mirror.py

Accelerometer board (pods 11 and 15). The flex file is drawn seen from the skin (KiCad x = d, y = Y). The board
file is drawn seen from above (from outside the arm). Laid face down on the flex, a point (x_b, y_b) of the board
footprint sits over flex footprint point (x_f, y_f) = (x_b, -y_b): looking from above turns the flex view into
its mirror image (x -> -x), and the board has to be turned 180 degrees in that view to match, which gives
(x, y) -> (-(-x), -y). So pad n must have the same x as flex land n, and the board's KiCad "up" (-y) points to +Y,
toward the elbow.

Optical board (pod 13). That board is drawn seen from the skin like the flex, so the mapping is the identity
(after the offset KiCad x = 103.1 + d, y = 89.0 + Y).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "boards" / "neurband_d_flex"))
import flex_d_params as P  # noqa: E402


def pads(path):
    s = Path(path).read_text()
    out = {}
    for m in re.finditer(r'\(pad "(\d+)" smd \w+\s*\(at ([-\d.]+) ([-\d.]+)', s):
        out[int(m.group(1))] = (float(m.group(2)), float(m.group(3)))
    return out


def board_pad_nets(pcb, ref):
    s = Path(pcb).read_text()
    i = s.find(f'(property "Reference" "{ref}"')
    start = s.rfind("(footprint ", 0, i)
    block = s[start:s.find("\n\t(footprint ", i) if s.find("\n\t(footprint ", i) > 0 else len(s)]
    return {int(n): net for n, net in re.findall(r'\(pad "(\d+)".*?\(net (?:\d+ )?"([^"]*)"\)', block, re.S)}


ok = True
flex = pads(ROOT / "boards/neurband_d_flex/neurband_d_flex.pretty/SensorLand_1x07_P0.8.kicad_mod")
acc = pads(ROOT / "boards/neurband_d_pod_acc/neurband_d_pod_acc.pretty/PodLand_1x07_P0.8_Bottom.kicad_mod")
nets = board_pad_nets(ROOT / "boards/neurband_d_pod_acc/neurband_d_pod_acc.kicad_pcb", "J1")
want = ["DGND", "CS", "SPI_SCK", "SPI_MOSI", "SPI_MISO", "INT_POD", "VDD_POD"]
assert [n if n else "CS" for n in P.TAB_SPI] == want
print("Accelerometer board, pad n -> flex land n (flex frame, mm from the land footprint origin):")
for n in range(1, 8):
    xb, yb = acc[n]
    xf, yf = xb, -yb
    hit = min(flex, key=lambda k: (flex[k][0] - xf) ** 2 + (flex[k][1] - yf) ** 2)
    good = hit == n and nets.get(n) == want[n - 1]
    ok &= good
    print(f"  pad {n} {nets.get(n):8s} board ({xb:+.2f}, {yb:+.2f}) -> flex ({xf:+.2f}, {yf:+.2f}) = land {hit} "
          f"{want[hit - 1]:8s} {'ok' if good else 'MISMATCH'}")

fit = json.loads((ROOT / "boards/neurband_d_pod_ppg/fit_proposal.json").read_text())
ppg = board_pad_nets(ROOT / "boards/neurband_d_pod_ppg/neurband_d_pod_ppg.kicad_pcb", "J1")
s = (ROOT / "boards/neurband_d_pod_ppg/neurband_d_pod_ppg.kicad_pcb").read_text()
i = s.find('(property "Reference" "J1"')
at = re.findall(r'\((?:at|translate) ([-\d.]+) ([-\d.]+)', s[s.rfind("(footprint ", 0, i):i])[0]
tab = pads(ROOT / "boards/neurband_d_pod_ppg/neurband_d_pod_ppg.pretty/PodTab_1x05_P0.8_Front.kicad_mod")
print("Optical board, pad n -> flex tab land n (module frame d, Y):")
for land in fit["tab"]["lands"]:
    n = land["n"]
    x = float(at[0]) + tab[n][0]
    y = float(at[1]) + tab[n][1]
    d, Y = round(x - 103.1, 3), round(y - 89.0, 3)
    good = abs(d - land["d"]) < 1e-6 and abs(Y - land["Y"]) < 1e-6 and ppg.get(n) == land["net"]
    ok &= good
    print(f"  pad {n} {ppg.get(n):8s} at d {d:+.2f}, Y {Y:.2f}; land {n} {land['net']:8s} at d {land['d']:+.2f}, "
          f"Y {land['Y']:.2f} {'ok' if good else 'MISMATCH'}")

# the routed flex board itself: land nets at pods 11 and 15, and the pod 13 tab land positions
flex_pcb = (ROOT / "boards/neurband_d_flex/neurband_d_flex.kicad_pcb").read_text()


def flex_footprint(match):
    i = flex_pcb.find(match)
    start = i if match.startswith("(footprint") else flex_pcb.rfind("(footprint ", 0, i)
    return flex_pcb[start:flex_pcb.find("\n\t(footprint ", i + 1)]


for ref, cs in (("TB11", "CS_ACC1"), ("TB15", "CS_ACC2")):
    blk = flex_footprint(f'(property "Reference" "{ref}"')
    got = {int(n): net for n, net in re.findall(r'\(pad "(\d+)".*?\(net (?:\d+ )?"([^"]*)"\)', blk, re.S)}
    exp = dict(enumerate(["DGND", cs, "SPI_SCK", "SPI_MOSI", "SPI_MISO", "INT_POD", "VDD_POD"], 1))
    good = got == exp
    ok &= good
    print(f"Flex {ref} land nets {[got.get(n) for n in range(1, 8)]} {'ok' if good else 'MISMATCH'}")
blk = flex_footprint('(footprint "neurband_d_flex:SensorTab_PPG_1x05_P0.8"')
tx, ty = map(float, re.search(r'\(translate ([-\d.]+) ([-\d.]+)\)', blk).groups())
for n, x, y, net in re.findall(r'\(pad "(\d+)" smd \w+.*?\(at ([-\d.]+) ([-\d.]+).*?\(net (?:\d+ )?"([^"]*)"\)', blk, re.S):
    d = round(tx + float(x) - P.X0 - P.pod_d(13), 3)
    Y = round(ty + float(y) - P.Y0, 3)
    land = fit["tab"]["lands"][int(n) - 1]
    good = abs(d - land["d"]) < 1e-6 and abs(Y - land["Y"]) < 1e-6 and net == land["net"] == ppg.get(int(n))
    ok &= good
    print(f"Flex pod 13 tab land {n} {net:8s} at d {d:+.2f}, Y {Y:.2f} against board pad {n} {'ok' if good else 'MISMATCH'}")
print("ALL OK" if ok else "MISMATCH FOUND")
sys.exit(0 if ok else 1)
