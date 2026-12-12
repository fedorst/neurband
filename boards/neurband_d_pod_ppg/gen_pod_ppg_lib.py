"""gen_pod_ppg_lib.py - symbols and footprints of the rev D pod optical board (MAXM86161, pod 13).

Run from the repo root:
  uv run --with-requirements boards/neurband_d_flex/requirements.txt python boards/neurband_d_pod_ppg/gen_pod_ppg_lib.py
Writes neurband_d_pod_ppg.kicad_sym and neurband_d_pod_ppg.pretty/*.kicad_mod.

The board is drawn seen from the skin: its F side carries the module, the capacitors and the five tab
pads, and faces the skin. KiCad x = 103.1 + d and y = 89.0 + Y in the module frame of
boards/neurband_d_pod_ppg/fit_proposal.json, the same view and axes as the flex KiCad file, so a pad
here sits at the same x and y as the flex tab land it meets (no mirror).
"""
from pathlib import Path
import sys

from KicadModTree import Footprint, FootprintType, Pad, Property, KicadFileHandler, Line

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "neurband_d_pod_acc"))
import pod_lib as L  # noqa: E402

LIB = HERE / "neurband_d_pod_ppg.pretty"


def rect(fp, start, end, layer, width):
    """Four lines; this KicadModTree version has no RectLine."""
    (x0, y0), (x1, y1) = start, end
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        fp.append(Line(start=a, end=b, layer=layer, width=width))
LIB.mkdir(exist_ok=True)
TAB = ["DGND", "VLED", "I2C_SDA", "I2C_SCL", "INT_PPG"]   # land 1 nearest the flex body


def module():
    """MAXM86161 OLGA-14 (ADI package outline 21-100309 rev B, land pattern 90-100106 rev A).
    Pads 0.66 x 0.40 mm, rows 1.90 mm apart, pitch 0.60 mm. Top view: pin 1 top left, 1-7 down the left."""
    fp = Footprint("Maxim_OLGA-14_2.9x4.3mm_P0.6mm", FootprintType.SMD)
    fp.setDescription("MAXM86161 14-pin OLGA, 2.9 x 4.3 x 1.4 mm, ADI land pattern 90-100106 (pads 0.66 x 0.40, "
                      "rows 1.90 apart, pitch 0.60). F.Fab shows the two optical windows from outline 21-100309.")
    fp.setTags("MAXM86161 OLGA optical PPG")
    fp.append(Property(name=Property.REFERENCE, text="REF**", at=[0, -2.9], layer="F.SilkS"))
    fp.append(Property(name=Property.VALUE, text="MAXM86161", at=[0, 2.9], layer="F.Fab"))
    for i in range(7):
        y = -1.8 + 0.6 * i
        fp.append(Pad(number=i + 1, type=Pad.TYPE_SMT, shape=Pad.SHAPE_RECT, at=[-0.95, y], size=[0.66, 0.40],
                      layers=["F.Cu", "F.Mask", "F.Paste"]))
        fp.append(Pad(number=14 - i, type=Pad.TYPE_SMT, shape=Pad.SHAPE_RECT, at=[0.95, y], size=[0.66, 0.40],
                      layers=["F.Cu", "F.Mask", "F.Paste"]))
    rect(fp, start=[-1.45, -2.15], end=[1.45, 2.15], layer="F.Fab", width=0.1)
    rect(fp, start=[-1.5, -2.25], end=[1.5, 2.25], layer="F.CrtYd", width=0.05)   # body maximum 3.0 x 4.4 (21-100309)
    # optical windows (top view): photodiode 2.03 x 1.74 centred 1.31 from the pin-1 edge, LEDs 2.01 x 0.80 centred 0.85 from the far edge
    rect(fp, start=[-1.015, -2.15 + 1.31 - 0.87], end=[1.015, -2.15 + 1.31 + 0.87], layer="F.Fab", width=0.05)
    rect(fp, start=[-1.005, 2.15 - 0.85 - 0.40], end=[1.005, 2.15 - 0.85 + 0.40], layer="F.Fab", width=0.05)
    fp.append(Line(start=[-1.6, -2.45], end=[-0.9, -2.45], layer="F.SilkS", width=0.1))   # pin 1 side mark
    KicadFileHandler(fp).writeFile(str(LIB / "Maxim_OLGA-14_2.9x4.3mm_P0.6mm.kicad_mod"))


def tab_pads():
    """Five pads on F.Cu along y, 0.9 (x) x 0.5 (y) at 0.8 mm pitch, pad 1 at the most negative y (toward the flex body)."""
    fp = Footprint("PodTab_1x05_P0.8_Front", FootprintType.SMD)
    fp.setDescription("Five pads that solder to the pod 13 flex tab lands (0.9 x 0.5 mm at 0.8 mm pitch). "
                      "Pad 1 is nearest the flex body (smallest Y).")
    fp.setTags("pod tab flex land optical")
    fp.excludeFromBOM = True
    fp.excludeFromPositionFiles = True
    fp.append(Property(name=Property.REFERENCE, text="REF**", at=[-1.0, 0], layer="F.Fab"))
    fp.append(Property(name=Property.VALUE, text="PodTab_PPG", at=[1.0, 0], layer="F.Fab"))
    for n in range(1, 6):
        fp.append(Pad(number=n, type=Pad.TYPE_SMT, shape=Pad.SHAPE_RECT, at=[0, (n - 3) * 0.8], size=[0.9, 0.5],
                      layers=["F.Cu", "F.Mask", "F.Paste"], solder_mask_margin=0.03))
    rect(fp, start=[-0.6, -2.0], end=[0.6, 2.0], layer="F.CrtYd", width=0.05)
    fp.append(Line(start=[-0.45, -2.0], end=[0.45, -2.0], layer="F.Fab", width=0.1))
    KicadFileHandler(fp).writeFile(str(LIB / "PodTab_1x05_P0.8_Front.kicad_mod"))


def symbols():
    maxm = L.box_symbol(
        "MAXM86161", "U", "neurband_d_pod_ppg:Maxim_OLGA-14_2.9x4.3mm_P0.6mm",
        "Optical PPG module, LEDs, photodiode and AFE, I2C, 3.0-5.5 V VLED, internal 1.8 V LDO, OLGA-14", 8, 5,
        left=[("1", "SDA", "bidirectional", 3), ("2", "SCL", "input", 1)],
        right=[("14", "~{INTB}", "open_collector", 1), ("13", "GPIO", "bidirectional", -1), ("6", "NC", "no_connect", -2),
               ("7", "NC", "no_connect", -3), ("8", "NC", "no_connect", -4)],
        top=[("3", "LDO_EN", "input", 0), ("5", "VLED", "power_in", 2), ("4", "VLDO", "power_out", 4), ("12", "VREF", "passive", 6)],
        bottom=[("9", "PGND", "power_in", -2), ("10", "GND_DIG", "power_in", 0), ("11", "GND_ANA", "power_in", 2)],
        datasheet="docs/datasheets/maxm86161.pdf")
    tab = L.box_symbol(
        "PodTab_PPG", "J", "neurband_d_pod_ppg:PodTab_1x05_P0.8_Front",
        "Five pads that solder to the pod 13 flex tab (DGND, VLED, I2C_SDA, I2C_SCL, INT_PPG)", 5, 4,
        right=[("3", "I2C_SDA", "passive", 2), ("4", "I2C_SCL", "passive", 0), ("5", "INT_PPG", "passive", -2)],
        left=[("2", "VLED", "passive", 2), ("1", "DGND", "passive", -2)], in_bom=False)
    L.write_symbol_lib(HERE / "neurband_d_pod_ppg.kicad_sym", [maxm, tab], "gen_pod_ppg_lib")


if __name__ == "__main__":
    module()
    tab_pads()
    symbols()
    print("wrote", sorted(p.name for p in LIB.iterdir()), "and neurband_d_pod_ppg.kicad_sym")
