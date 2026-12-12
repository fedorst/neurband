"""gen_pod_acc_lib.py - symbols and footprint of the rev D pod accelerometer board.

Run from the repo root:
  uv run --with-requirements boards/neurband_d_flex/requirements.txt python boards/neurband_d_pod_acc/gen_pod_acc_lib.py
Writes neurband_d_pod_acc.kicad_sym and neurband_d_pod_acc.pretty/PodLand_1x07_P0.8_Bottom.kicad_mod.

Mirror rule (checked in check_mirror.py): the flex land footprint SensorLand_1x07_P0.8 has its pads on
B.Cu at x = (n - 4) * 0.8 and is drawn seen from the skin. This board is drawn seen from above with its
pads on B.Cu at the same x. Face down on the flex, the board is turned 180 degrees about the board
normal relative to the flex view, which maps board x to flex x and board y to minus flex y. Pad n
therefore lands on land n, and the board's KiCad up direction points toward the elbow.
"""
from pathlib import Path

from KicadModTree import Footprint, FootprintType, Pad, Property, KicadFileHandler, Line

import pod_lib as L

HERE = Path(__file__).resolve().parent
LIB = HERE / "neurband_d_pod_acc.pretty"
LIB.mkdir(exist_ok=True)
NETS = ["DGND", "CS", "SPI_SCK", "SPI_MOSI", "SPI_MISO", "INT_POD", "VDD_POD"]   # flex TAB_SPI order, pad 2 = this pod's select


def footprint():
    fp = L.land_row(Footprint, FootprintType, Pad, Property, Line, "PodLand_1x07_P0.8_Bottom",
                    "Seven pads on B.Cu, 0.5 x 0.9 mm at 0.8 mm pitch, mating the flex SensorLand_1x07_P0.8 "
                    "face to face. Pad 1 at x = -2.4, same coordinates as the flex land.",
                    NETS, 0.8, (0.5, 0.9), "B")
    KicadFileHandler(fp).writeFile(str(LIB / "PodLand_1x07_P0.8_Bottom.kicad_mod"))


def symbols():
    lis = L.box_symbol(
        "LIS2DW12", "U", "Package_LGA:LGA-12_2x2mm_P0.5mm",
        "3-axis MEMS accelerometer, I2C/SPI, 1.62-3.6 V, LGA-12 2x2 mm (ST DS11811)", 6, 5,
        left=[("2", "CS", "input", 3), ("1", "SCL/SPC", "input", 1), ("4", "SDA/SDI/SDO", "bidirectional", -1),
              ("3", "SDO/SA0", "bidirectional", -3)],
        right=[("12", "INT1", "output", 1), ("11", "INT2", "output", -1)],
        top=[("9", "VDD", "power_in", 2), ("10", "VDD_IO", "power_in", 4)],
        bottom=[("6", "GND", "power_in", -2), ("8", "GND", "power_in", 0), ("7", "RES", "passive", 2),
                ("5", "NC", "no_connect", 4)],
        datasheet="https://www.st.com/resource/en/datasheet/lis2dw12.pdf")
    land = L.box_symbol(
        "PodLand_SPI", "J", "neurband_d_pod_acc:PodLand_1x07_P0.8_Bottom",
        "Seven pads that solder face down onto the flex SensorLand_1x07_P0.8 (SPI pod bus)", 5, 5,
        right=[("2", "CS", "passive", 4), ("3", "SPI_SCK", "passive", 2), ("4", "SPI_MOSI", "passive", 0),
               ("5", "SPI_MISO", "passive", -2), ("6", "INT_POD", "passive", -4)],
        left=[("7", "VDD_POD", "passive", 2), ("1", "DGND", "passive", -2)], in_bom=False)
    L.write_symbol_lib(HERE / "neurband_d_pod_acc.kicad_sym", [lis, land], "gen_pod_acc_lib")


if __name__ == "__main__":
    footprint()
    symbols()
    print("wrote", sorted(p.name for p in LIB.iterdir()), "and neurband_d_pod_acc.kicad_sym")
