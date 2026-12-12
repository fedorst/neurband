"""gen_flex_d_lib.py - footprints and symbols of the rev D electrode flex.

Footprints are built with KiCad's library tools (KicadModTree, pinned in requirements.txt), as the
rev C flex does. The symbols follow the layout of KiCad's script-generated generic connectors.
Run from the repo root:
  uv run --with-requirements boards/neurband_d_flex/requirements.txt python boards/neurband_d_flex/gen_flex_d_lib.py
Writes neurband_d_flex.pretty/*.kicad_mod and neurband_d_flex.kicad_sym beside this file.
"""
from pathlib import Path
import uuid

from KicadModTree import Footprint, FootprintType, Pad, Polygon, Property, KicadFileHandler

import flex_d_params as P

HERE = Path(__file__).resolve().parent
LIB = HERE / "neurband_d_flex.pretty"
LIB.mkdir(exist_ok=True)


def base(name, descr, tags, ref_at, val_at):
    fp = Footprint(name, FootprintType.SMD)
    fp.setDescription(descr)
    fp.setTags(tags)
    fp.excludeFromBOM = False                # the schematic symbols are plain parts; the flex has no assembly BOM
    fp.excludeFromPositionFiles = True
    fp.append(Property(name=Property.REFERENCE, text="REF**", at=list(ref_at), layer="F.Fab"))
    fp.append(Property(name=Property.VALUE, text=name, at=list(val_at), layer="F.Fab"))
    return fp


def tail():
    """61 contacts on B.Cu. Origin: the middle of the tail tip. +x runs into the flex, +y toward the elbow."""
    fp = base("FlexTail_CAX_AFE03_61", "Mating tail for CAX-AFE03-61XMB-1.0H (61 contacts, 0.30 mm pitch, lower contact). "
              "Tip row holds circuits 1, 3 ... 61 and the second row 2, 4 ... 60, per the CAX customer drawing. "
              f"Tail {P.TAIL_W:.1f} +/- 0.05 mm wide, {P.TAIL_T} mm thick at the contacts, bare for {P.EXPOSED} mm.",
              "FPC tail 61 0.30mm CAX AFE03", (4.5, -10.2), (4.5, 10.2))
    for n in range(1, P.N_PINS + 1):
        a, b = P.ODD_ROW if n % 2 else P.EVEN_ROW
        fp.append(Pad(number=n, type=Pad.TYPE_SMT, shape=Pad.SHAPE_RECT, at=[(a + b) / 2, P.pin_y(n)],
                      size=[b - a, P.FINGER_W], layers=["B.Cu"]))
    fp.allow_soldermask_bridges = True       # the whole contact field is bare, as the connector drawing shows
    h = P.TAIL_W / 2
    fp.append(Polygon(shape=[(0, -h), (P.EXPOSED, -h), (P.EXPOSED, h), (0, h)], layer="B.Mask", width=0, fill=True))
    KicadFileHandler(fp).writeFile(str(LIB / "FlexTail_CAX_AFE03_61.kicad_mod"))


def triplet():
    """One pod: P, bias and N pads on F.Cu. Origin: the bias pad. P is toward the hand (-y)."""
    fp = base("Electrode_Triplet_D6.5_P10", "Skin electrode triplet: P, bias and N pads, 6.5 mm, 10 mm apart along the arm. "
              "Hard gold. The coverlay opening is 6.3 mm, so the film holds each pad edge.",
              "electrode EMG pad hard gold", (0, -14.2), (0, 14.2))
    for num, y in ((1, -10.0), (2, 0.0), (3, 10.0)):
        fp.append(Pad(number=num, type=Pad.TYPE_SMT, shape=Pad.SHAPE_CIRCLE, at=[0, y], size=[P.PAD_D, P.PAD_D],
                      layers=["F.Cu", "F.Mask"], solder_mask_margin=(P.PAD_OPEN - P.PAD_D) / 2))
    KicadFileHandler(fp).writeFile(str(LIB / "Electrode_Triplet_D6.5_P10.kicad_mod"))


def sensor_land():
    """Seven solder lands on B.Cu (the face away from the skin). Origin: pad 4. Pad 1 is toward the tail."""
    fp = base("SensorLand_1x07_P0.8", "Seven solder lands, 0.5 x 0.9 mm at 0.8 mm pitch, on the face away from the skin, "
              "for a pod sensor board.", "pod sensor land flex", (0, -1.6), (0, 1.6))
    for n in range(1, 8):
        fp.append(Pad(number=n, type=Pad.TYPE_SMT, shape=Pad.SHAPE_RECT, at=[(n - 4) * P.TAB_PITCH, 0],
                      size=list(P.TAB_PAD), layers=["B.Cu", "B.Mask", "B.Paste"], solder_mask_margin=0.03))
    KicadFileHandler(fp).writeFile(str(LIB / "SensorLand_1x07_P0.8.kicad_mod"))


def ppg_tab():
    """Five lands on B.Cu for the optical board, on the pod 13 tab. Origin: land 3. Land 1 is nearest the body (-y)."""
    T = P.PPG_TAB
    fp = base("SensorTab_PPG_1x05_P0.8", "Five solder lands, 0.9 x 0.5 mm at 0.8 mm pitch along the arm, on the face away "
              "from the skin, on the pod 13 tab. One copper layer, no vias on the tab.", "optical tab land flex", (2.2, 0), (-2.2, 0))
    for n in range(1, 6):
        fp.append(Pad(number=n, type=Pad.TYPE_SMT, shape=Pad.SHAPE_RECT, at=[0, (n - 3) * T["land_pitch"]],
                      size=list(T["land_size"]), layers=["B.Cu", "B.Mask", "B.Paste"], solder_mask_margin=0.03))
    KicadFileHandler(fp).writeFile(str(LIB / "SensorTab_PPG_1x05_P0.8.kicad_mod"))


# ---------------- symbols ----------------
def q(s):
    return '"' + str(s).replace('"', "'") + '"'


def prop(name, value, x, y, hide=False):
    return (f'\t\t(property {q(name)} {q(value)}\n\t\t\t(at {x} {y} 0)\n'
            + ('\t\t\t(hide yes)\n' if hide else '')
            + '\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n')


def symbol(name, ref, left, right, footprint, descr, width=20.32, right_pitch=4):
    """A plain box. left: signal pins at 2.54 mm. right: supply and ground pins, right_pitch x 1.27 mm apart,
    so that a power symbol fits beside each. Both lists hold (number, name, type)."""
    rows = max(len(left), (len(right) - 1) * right_pitch // 2 + 1)
    top = round(2.54 * (rows - 1) / 2 / 2.54) * 2.54
    bottom = round(top - 2.54 * (rows - 1), 2)
    half = width / 2
    out = [f'\t(symbol {q(name)}\n\t\t(pin_names\n\t\t\t(offset 1.016)\n\t\t)\n\t\t(exclude_from_sim no)\n\t\t(in_bom no)\n\t\t(on_board yes)\n']
    out.append(prop("Reference", ref, 0, round(top + 3.81, 2)))
    out.append(prop("Value", name, 0, round(bottom - 3.81, 2)))
    out.append(prop("Footprint", footprint, 0, 0, hide=True))
    out.append(prop("Datasheet", "", 0, 0, hide=True))
    out.append(prop("Description", descr, 0, 0, hide=True))
    out.append(f'\t\t(symbol {q(name + "_0_1")}\n\t\t\t(rectangle\n\t\t\t\t(start {-half} {round(top + 1.27, 2)})\n'
               f'\t\t\t\t(end {half} {round(bottom - 1.27, 2)})\n'
               '\t\t\t\t(stroke\n\t\t\t\t\t(width 0.254)\n\t\t\t\t\t(type default)\n\t\t\t\t)\n'
               '\t\t\t\t(fill\n\t\t\t\t\t(type background)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n')
    out.append(f'\t\t(symbol {q(name + "_1_1")}\n')
    for side, pins, pitch, x, ang in ((-1, left, 2.54, -half - 3.81, 0), (1, right, 1.27 * right_pitch, half + 3.81, 180)):
        for i, (num, pname, ptype) in enumerate(pins):
            y = round(top - pitch * i, 2)
            out.append(f'\t\t\t(pin {ptype} line\n\t\t\t\t(at {x} {y} {ang})\n\t\t\t\t(length 3.81)\n'
                       f'\t\t\t\t(name {q(pname)}\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n'
                       f'\t\t\t\t(number {q(num)}\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n\t\t\t)\n')
    out.append('\t\t)\n\t\t(embedded_fonts no)\n\t)\n')
    return "".join(out)


POWER = ("AGND", "DGND", "VDD_POD", "VLED")


def split(pins):
    """Signals on the left in pin order; rails first and grounds after them on the right."""
    left = [p for p in pins if p[1] not in POWER]
    right = [p for p in pins if p[1] in ("VDD_POD", "VLED")] + [p for p in pins if p[1] in ("AGND", "DGND")]
    return left, right


def symbols():
    nets = P.tail_nets()
    tail_pins = [(n, nets[n] or "NC", "passive" if nets[n] else "no_connect") for n in range(1, P.N_PINS + 1)]
    spi = [(i + 1, name or "CS", "passive") for i, name in enumerate(P.TAB_SPI)]
    ppg = [(i + 1, name, "passive") for i, name in enumerate(P.TAB_PPG5)]
    body = "".join([
        symbol("FlexTail_J2_61", "J", *split(tail_pins), "neurband_d_flex:FlexTail_CAX_AFE03_61",
               "Flex tail that mates with J2 (CAX-AFE03-61XMB-1.0H) on the EMG side board. Pin names follow the J2 pin list.",
               width=25.4, right_pitch=8),
        symbol("Electrode_Triplet", "E", [(1, "P", "passive"), (2, "BIAS", "passive"), (3, "N", "passive")], [],
               "neurband_d_flex:Electrode_Triplet_D6.5_P10", "One pod's three skin pads: P, bias and N.", width=10.16),
        symbol("SensorLand_SPI", "TB", *split(spi), "neurband_d_flex:SensorLand_1x07_P0.8",
               "Solder lands for a pod sensor board on the SPI pod bus (BMP581 or LIS2DW12).", width=22.86, right_pitch=8),
        symbol("SensorTab_PPG", "TB", *split(ppg), "neurband_d_flex:SensorTab_PPG_1x05_P0.8",
               "Five solder lands on the pod 13 tab for the optical board (MAXM86161, I2C).", width=22.86, right_pitch=8),
    ])
    text = ('(kicad_symbol_lib\n\t(version 20251024)\n\t(generator "gen_flex_d_lib")\n\t(generator_version "1.0")\n' + body + ')\n')
    (HERE / "neurband_d_flex.kicad_sym").write_text(text)


if __name__ == "__main__":
    tail(); triplet(); sensor_land(); ppg_tab(); symbols()
    print("wrote", sorted(p.name for p in LIB.iterdir()), "and neurband_d_flex.kicad_sym")
