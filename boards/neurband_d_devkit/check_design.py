"""Export the rev D schematic and check its electrical connections with KiCad and Python."""
from collections import Counter
from pathlib import Path
import csv
import json
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

SCHEMATIC = Path(__file__).resolve().with_name("neurband_d_devkit.kicad_sch")

# A control net has exactly these endpoints. Supply rails may have additional loads.
CONTROLS = {
    "ADC_CS1": "U1.11 U3.39 R238.2",
    "ADC_CS2": "U1.12 U4.39 R239.2",
    "ADC_MOSI": "U1.13 U3.34 U4.34",
    "ADC_MISO": "U1.15 U3.43 U4.43",
    "ADC_SCK": "U1.14 U3.40 U4.40",
    "ADC_PWDN": "U1.5 U3.35 U4.35 R242.2",
    "ADC_RESET": "U1.9 U3.36 U4.36 R240.2",
    "ADC_START": "U1.8 U3.38 U4.38 R241.2",
    "ADC_DRDY": "U1.10 U3.47",
    "IMU_SYNC_REF": "U1.30 R309.1",
    "/Sensors and storage/IMU_SYNC": "R309.2 U5.9",
    "/Electrode front ends/ADC_CLK": "U3.37 U4.37 Y1.3",
    "BIAS": "C229.1 J2.20 R236.2",
    "/Electrode front ends/RLD_DRV": "C228.1 R235.1 R236.1 U3.62 U3.63",
    "AUX_SCK": "U1.1 U5.13 U6.2",
    "AUX_MISO": "U1.4 U5.1 U6.5",
    "AUX_MOSI": "U1.2 U5.14 U6.3",
    "IMU_CS": "R302.2 U1.52 U5.12 U6.12",
    "SD_CS": "R303.2 U1.3 U6.4",
    "/Sensors and storage/SD_CLK_SRC": "R301.1 U6.10",
    "/Sensors and storage/SD_CLK": "R301.2 U7.3",
    "/Sensors and storage/SD_DI": "R306.2 U6.9 U7.5",
    "/Sensors and storage/SD_DO": "R307.2 U6.7 U7.6",
    "/Sensors and storage/SD_CS_3V": "R305.2 U6.8 U7.2",
    "/USB:D_P": "TP3.1 U1.19 D1.1",
    "/USB:D_N": "TP2.1 U1.20 D1.2",
    "SPI_SCK": "J2.44 U1.22",
    "SPI_MOSI": "J2.45 U1.24",
    "SPI_MISO": "J2.46 U1.16",
    "I2C_SCL": "J2.56 U1.25 U2.E3 R101.1",
    "I2C_SDA": "J2.55 U1.26 U2.E5 R102.1",
    "INT_PMIC": "U1.28 U2.E6",
    "IMU_INT": "U1.23 U5.4",
    "INT_PPG": "J2.57 U1.27 R310.2",
    "INT_POD": "J2.53 U1.29 R317.2",
    "/P1.20/XL1": "U1.48 X2.2",
    "/P1.21/XL2": "U1.49 X2.1",
    "/NRESET": "TP7.1 U1.33",
    "/SWDCLK": "TP5.1 U1.31",
    "/SWDIO": "TP6.1 U1.32",
    "/Battery and regulators/LED0": "LD1.3 U2.A1",
    "/Battery and regulators/LED1": "LD1.4 U2.A2",
    "/Battery and regulators/LED2": "LD1.2 U2.A3",
}

SUPPLIES = {
    "GND": "U1.53 D1.3 TP4.1 X1.2 X1.4 J2.1 J2.10 J2.19 J2.29 J2.38 J2.39 J2.40 J2.43 J2.54 J2.58 U3.41 U4.41 U3.52 U4.52 R241.1 R242.1 AE1.2 J1.1 U3.42 U3.44 U3.45 U3.46 U4.42 U4.44 U4.45 U4.46",
    "VBAT": "J1.3 U2.D1 U2.D2",
    "VBUSIN": "TP1.1 R1.2 U2.B1 U2.B2",
    "/VBUS": "U1.17 R1.1",
    "VOUT1": "U1.6 U1.42 U1.51 U2.B6 U2.B4 U2.E4 U3.48 U4.48 U3.50 U4.50 Y1.4 U5.5 U5.8 U6.1 TP8.1 R238.1 R239.1 R240.1",
    "VOUT2": "U2.C6 U6.11 U7.8 R237.1",
    "/Electrode front ends/AVDD_AFE": "R237.2 U3.19 U4.19 U4.62 U3.17 U3.18 U4.17 U4.18",
    "VOUTLDO1": "U2.A4 J2.41",
    "VOUTLDO2": "U2.A5 J2.42",
    "VSYS": "U2.C1 U2.C2 U2.B5 LD1.1",
    "/RF": "AE1.1 L3.2",
}


def check_connections(root):
    nets = {
        net.get("name"): {f"{p.get('ref')}.{p.get('pin')}" for p in net.findall("node")}
        for net in root.findall("./nets/net")
    }
    parts = {part.get("ref"): part for part in root.findall("./components/comp")}
    counts = Counter()

    def require(group, name, pins, *, exact=True):
        expected = set(pins.split())
        actual = nets.get(name, set())
        missing = expected - actual
        unexpected = actual - expected if exact else set()
        if missing or unexpected:
            raise ValueError(f"{name}: missing {sorted(missing)}, unexpected {sorted(unexpected)}")
        counts[group] += 1

    def value(ref, wanted):
        actual = parts[ref].findtext("value")
        if actual != wanted:
            raise ValueError(f"{ref}: expected {wanted}, found {actual}")
        counts["component values"] += 1

    for index in range(16):
        for side, polarity in enumerate("PN"):
            connector = (2, 11, 21, 30)[index // 4] + 2 * (index % 4) + side
            resistor = f"R{201 + 2 * index + side}"
            adc = f"U{3 + index // 8}"
            pin = 16 - 2 * (index % 8) - side
            require("electrode connections", f"CH{index + 1}_{polarity}", f"J2.{connector} {resistor}.1")
            adc_net = f"Net-({adc}-IN{index % 8 + 1}{polarity})"
            require("electrode connections", adc_net, f"{resistor}.2 {adc}.{pin}")
            value(resistor, "10 kR")

    selects = zip(("PRESS1", "PRESS2", "PRESS3", "PRESS4", "ACC1", "ACC2"), (39, 40, 41, 47, 50, 7))
    for index, (device, pin) in enumerate(selects):
        require("pod selects", "CS_" + device, f"J2.{47 + index} U1.{pin} R{311 + index}.2")
    for name, pins in CONTROLS.items():
        require("control nets", name, pins)
    for name, pins in SUPPLIES.items():
        require("supply and RF nets", name, pins, exact=False)
    value("R103", "47k")
    value("R104", "150k")
    for ref, part in parts.items():
        if not part.findtext("footprint"):
            raise ValueError(f"{ref}: missing footprint")
    for ref, expected in {
        "LD1": "Devkit:Kingbright_APHF1608",
        "L101": "Devkit:INDC2016X10N",
        "L102": "Devkit:INDC2016X10N",
        "J1": "Connector_Wire:SolderWire-0.1sqmm_1x03_P3.6mm_D0.4mm_OD1mm",
        "AE1": "RF_Antenna:Texas_SWRA117D_2.4GHz_Right",
        "SW1": "Button_Switch_SMD:SW_SPST_PTS810",
    }.items():
        actual = parts[ref].findtext("footprint")
        if actual != expected:
            raise ValueError(f"{ref}: expected footprint {expected}, found {actual}")
    return counts


def check_erc(report):
    # ADS1298 unused GPIOs go to DGND, and unused pace/test pins go to AVDD.
    # Also check the real rail names above so the power flags alone cannot mask a miswire.
    allowed = {
        frozenset((f"{adc}.{pin}", "#FLG011.1" if pin in (17, 18) else "#FLG02.1"))
        for adc in ("U3", "U4") for pin in (17, 18, 42, 44, 45, 46)
    }
    warnings = 0
    for sheet in report["sheets"]:
        for finding in sheet["violations"]:
            ends = []
            for item in finding["items"]:
                match = re.match(r"Symbol (\S+) Pin (\S+) ", item["description"])
                if match:
                    ends.append(".".join(match.groups()))
            if (finding["severity"] == "warning" and finding["type"] == "pin_to_pin"
                    and len(finding["items"]) == 2 and frozenset(ends) in allowed):
                warnings += 1
            else:
                raise ValueError(f"ERC {sheet['path']}: {finding}")
    return warnings


def test_swapped_polarity(root):
    """Mutate the exported copy only: exercise the same check against a known bad circuit."""
    nodes = {p.get("pin"): p for p in root.findall("./nets/net/node[@ref='U3']")}
    nodes["15"].set("pin", "16")
    nodes["16"].set("pin", "15")
    try:
        check_connections(root)
    except ValueError as error:
        if "Net-(U3-IN1P)" in str(error) and "U3.16" in str(error):
            return
        raise
    raise RuntimeError("The checker accepted a swapped differential pair")


def check_board_anchors(directory):
    places = Path(directory) / "placements.csv"
    board = SCHEMATIC.with_suffix(".kicad_pcb")
    subprocess.run(["kicad-cli", "pcb", "export", "pos", "--format", "csv", "--units", "mm",
                    "-o", str(places), str(board)], check=True)
    with places.open() as stream:
        footprints = {row["Ref"]: row for row in csv.DictReader(stream)}
    # KiCad's placement-file Y is Cartesian, the negative of the editor coordinate.
    anchors = {
        "AE1": (103.8, 90.15, 0, "top"),
        "J2": (100.0, 113.05, 90, "top"),
        "J1": (84.35, 105.9, 270, "bottom"),
    }
    for index in range(4):
        anchors[f"TP{index + 1}"] = (round(86.8 + 2.54 * index, 2), 87.7, 0, "bottom")
    for ref, expected in anchors.items():
        row = footprints[ref]
        actual = (float(row["PosX"]), -float(row["PosY"]), float(row["Rot"]) % 360, row["Side"])
        if actual != expected:
            raise ValueError(f"{ref}: mechanical anchor moved, expected {expected}, found {actual}")
    return len(anchors)


def main():
    with tempfile.TemporaryDirectory() as directory:
        xml = Path(directory) / "schematic.xml"
        erc = Path(directory) / "erc.json"
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                        "-o", str(xml), str(SCHEMATIC)], check=True)
        subprocess.run(["kicad-cli", "sch", "erc", "--format", "json",
                        "-o", str(erc), str(SCHEMATIC)], check=True)
        root = ET.parse(xml).getroot()
        counts = check_connections(root)
        reviewed = check_erc(json.loads(erc.read_text()))
        anchors = check_board_anchors(directory)
        test_swapped_polarity(root)
        print(f"PASS: {sum(counts.values())} electrical assertions, all footprints assigned, {anchors} board anchors.")
        print(", ".join(f"{count} {name}" for name, count in counts.items()))
        print(f"ERC: {reviewed} reviewed ADC warnings. Deliberately swapped ADC pins detected.")


if __name__ == "__main__":
    main()
