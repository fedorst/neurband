"""Export the two rev D schematics and check their electrical connections with KiCad and Python.

This copy checks the module floorplan trial in build/centre-module-floorplan/centre, where a Fanstel
BM20BC module replaces the bare nRF54LM20B. U1's pins are the module's pad names (A1 to K9). The
side board is the unchanged copy in ../neurband_d_afe. Every net must reach the same far ends as on
the canonical board, the joint to J4 included.

The devkit is two boards joined by a 32-contact flat cable. The centre board (this folder) holds the
processor, radio, power, IMU and storage. The EMG side board (../neurband_d_afe) holds J2 and the two
ADS1298s. Centre J3 pin n meets side J4 pin 33 - n, because the cable runs straight across from one
connector to the other and the two connectors face each other. The checker joins the two netlists
through that cable and then checks the circuit as one."""
from collections import Counter
from pathlib import Path
import csv
import json
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

SCHEMATIC = Path(__file__).resolve().with_name("neurband_d_devkit.kicad_sch")
SIDE_SCHEMATIC = Path(__file__).resolve().parents[1] / "neurband_d_afe" / "neurband_d_afe.kicad_sch"

# U3 and U4 are ADS1298CZXGR in the 64-ball NFBGA (ZXG). The assertions below keep the TQFP-64
# pin numbers of TI's datasheet, which are easier to read, and BALL turns each into its ball name
# (TI ADS1298 datasheet SBAS459K, pin tables for both packages).
BALL = {1: "A2", 2: "A1", 3: "B2", 4: "B1", 5: "C2", 6: "C1", 7: "D2", 8: "D1", 9: "E2", 10: "E1", 11: "F2", 12: "F1", 13: "G2", 14: "G1", 15: "H2", 16: "H1", 17: "E3", 18: "F3", 19: "A4", 20: "A5", 21: "A6", 22: "B4", 23: "B5", 24: "H3", 25: "H4", 26: "G3", 27: "G4", 28: "H5", 29: "F4", 30: "H6", 31: "E4", 32: "C5", 33: "C7", 34: "H8", 35: "G5", 36: "G6", 37: "G8", 38: "G7", 39: "F7", 40: "F8", 41: "F6", 42: "F5", 43: "E8", 44: "E7", 45: "E6", 46: "E5", 47: "D6", 48: "C8", 49: "D7", 50: "D8", 51: "H7", 52: "B8", 53: "A8", 54: "A7", 55: "B7", 56: "B6", 57: "D4", 58: "D5", 59: "C6", 60: "C4", 61: "C3", 62: "A3", 63: "B3", 64: "D3"}


def ball(pin):
    """Turn "U3.39" into "U3.F7". Other parts' pins pass unchanged."""
    ref, _, number = pin.partition(".")
    if ref in ("U3", "U4") and number.isdigit():
        return f"{ref}.{BALL[int(number)]}"
    return pin


# Centre board J3 pin -> net. Side board J4 pin 33 - n carries the same net.
JOINT = {
    1: "GND", 2: "VOUTLDO2", 3: "VOUTLDO1", 4: "GND", 5: "INT_PPG", 6: "I2C_SCL", 7: "I2C_SDA",
    8: "GND", 9: "INT_POD", 10: "CS_ACC2", 11: "CS_ACC1", 12: "CS_PRESS4", 13: "CS_PRESS3",
    14: "CS_PRESS2", 15: "CS_PRESS1", 16: "SPI_MISO", 17: "SPI_MOSI", 18: "SPI_SCK", 19: "GND",
    20: "ADC_PWDN", 21: "ADC_RESET", 22: "ADC_START", 23: "ADC_DRDY", 24: "ADC_CS2", 25: "ADC_CS1",
    26: "ADC_MISO", 27: "ADC_MOSI", 28: "ADC_SCK", 29: "GND", 30: "VOUT1", 31: "VOUT2", 32: "GND",
}

# A control net has exactly these endpoints. Supply rails may have additional loads.
CONTROLS = {
    "ADC_CS1": "U1.B5 U3.39 R238.2",
    "ADC_CS2": "U1.B6 U4.39 R239.2",
    "ADC_MOSI": "U1.C9 U3.34 U4.34",
    "ADC_MISO": "U1.D8 U3.43 U4.43",
    "ADC_SCK": "U1.A7 U3.40 U4.40",
    "ADC_PWDN": "U1.B2 U3.35 U4.35 R242.2",
    "ADC_RESET": "U1.B3 U3.36 U4.36 R240.2",
    "ADC_START": "U1.B4 U3.38 U4.38 R241.2",
    "ADC_DRDY": "U1.A6 U3.47",
    "IMU_SYNC_REF": "U1.J8 R309.1",
    "/Sensors and storage/IMU_SYNC": "R309.2 U5.9",
    "/Electrode front ends/ADC_CLK": "U3.37 U4.37 Y1.3",
    "BIAS": "C229.1 J2.20 R236.2",
    "/Electrode front ends/RLD_DRV": "C228.1 R235.1 R236.1 U3.62 U3.63",
    "AUX_SCK": "U1.F5 U5.13 U6.2",
    "AUX_MISO": "U1.J6 U5.1 U6.5",
    "AUX_MOSI": "U1.K6 U5.14 U6.3",
    "IMU_CS": "R302.2 U1.K7 U5.12 U6.12",
    "SD_CS": "R303.2 U1.K5 U6.4",
    "/Sensors and storage/SD_CLK_SRC": "R301.1 U6.10",
    "/Sensors and storage/SD_CLK": "R301.2 U7.3",
    "/Sensors and storage/SD_DI": "R306.2 U6.9 U7.5",
    "/Sensors and storage/SD_DO": "R307.2 U6.7 U7.6",
    "/Sensors and storage/SD_CS_3V": "R305.2 U6.8 U7.2",
    "/USB:D_P": "TP3.1 U1.G7 D1.1",
    "/USB:D_N": "TP2.1 U1.G6 D1.2",
    "SPI_SCK": "J2.44 U1.F9",
    "SPI_MOSI": "J2.45 U1.E9",
    "SPI_MISO": "J2.46 U1.G9",
    "I2C_SCL": "J2.56 U1.A3 U2.14 R101.1",
    "I2C_SDA": "J2.55 U1.A5 U2.13 R102.1",
    "INT_PMIC": "U1.K9 U2.8",
    "IMU_INT": "U1.K8 U5.4",
    "INT_PPG": "J2.57 U1.J9 R310.2",
    "INT_POD": "J2.53 U1.D9 R317.2",
    "/NRESET": "TP7.1 U1.G2",
    "/SWDCLK": "TP5.1 U1.K3",
    "/SWDIO": "TP6.1 U1.J3",
    "/Battery and regulators/LED0": "LD1.3 U2.25",
    "/Battery and regulators/LED1": "LD1.4 U2.26",
    "/Battery and regulators/LED2": "LD1.2 U2.27",
}

SUPPLIES = {
    "GND": "U1.A1 U1.B1 U1.C1 U1.D1 U1.E1 U1.F1 U1.G1 U1.H1 U1.J1 U1.K1 U1.B7 U1.A9 U1.B9 U1.H8 D1.3 TP4.1 J2.1 J2.10 J2.19 J2.29 J2.38 J2.39 J2.40 J2.43 J2.54 J2.58 U3.41 U4.41 U3.52 U4.52 R241.1 R242.1 J1.1 U3.42 U3.44 U3.45 U3.46 U4.42 U4.44 U4.45 U4.46",
    "VBAT": "J1.3 U2.19",
    "VBUSIN": "TP1.1 R1.2 U2.21",
    "/VBUS": "U1.H7 R1.1 C12.2",
    "/VDD_MOD": "U1.B8 U1.C7 U1.C8 C1.2 C2.1 C13.2 FB2.2",
    "VOUT1": "R3.1 U2.1 U2.28 U2.12 U3.48 U4.48 U3.50 U4.50 Y1.4 U5.5 U5.8 U6.1 TP8.1 R238.1 R239.1 R240.1",
    "VOUT2": "U2.32 U6.11 U7.8 R237.1",
    "/Electrode front ends/AVDD_AFE": "R237.2 U3.19 U4.19 U4.62 U3.17 U3.18 U4.17 U4.18",
    "VOUTLDO1": "U2.29 J2.41",
    "VOUTLDO2": "U2.31 J2.42",
    "VSYS": "U2.20 U2.30 LD1.1",
}


def read_netlist(root):
    nets = {
        net.get("name"): {f"{p.get('ref')}.{p.get('pin')}" for p in net.findall("node")}
        for net in root.findall("./nets/net")
    }
    parts = {part.get("ref"): part for part in root.findall("./components/comp")}
    return nets, parts


def join_boards(centre, side):
    """Check the joint cable, then join the two netlists into one with the cable made transparent."""
    (cnets, cparts), (snets, sparts) = centre, side
    shared = set(cparts) & set(sparts)
    if shared:
        raise ValueError(f"reference designators on both boards: {sorted(shared)}")
    pin_net = {}
    for nets, ref in ((cnets, "J3"), (snets, "J4")):
        for name, pins in nets.items():
            for pin in pins:
                if pin.startswith(ref + "."):
                    pin_net[pin] = name
    for pin, name in JOINT.items():
        centre_net, side_net = pin_net.get(f"J3.{pin}"), pin_net.get(f"J4.{33 - pin}")
        if centre_net != name or side_net != name:
            raise ValueError(f"joint pin J3.{pin} / J4.{33 - pin}: expected {name}, "
                             f"found {centre_net} / {side_net}")
    if pin_net.get("J3.MP") != "GND" or pin_net.get("J4.MP") != "GND":
        raise ValueError("joint connector shells must be on GND")
    for name in snets:
        if re.match(r"CH\d+_[PN]$|BIAS$|Net-\(U[34]-IN", name) and any(p.startswith("J4.") for p in snets[name]):
            raise ValueError(f"EMG net {name} crosses the joint")
    nets = {}
    for source in (cnets, snets):
        for name, pins in source.items():
            nets.setdefault(name, set()).update(p for p in pins if not p.startswith(("J3.", "J4.")))
    parts = {**cparts, **sparts}
    return nets, parts


# Nordic nPM1300 QEAA pin assignments, including the exposed ground pad (33).
# A leading slash below denotes a local power-sheet net.
PMIC_NETS = (
    "VOUT1", "PVSS1", "/SW1", "VSYS", "/SW2", "PVSS2", "NC:GPIO0", "INT_PMIC",
    "NC:GPIO2", "NC:GPIO3", "NC:GPIO4", "VOUT1", "I2C_SDA", "I2C_SCL", "/SHPHLD",
    "/VSET2", "/VSET1", "/NTC", "VBAT", "VSYS", "VBUSIN", "VBUSOUT", "NC:CC1", "NC:CC2",
    "/LED0", "/LED1", "/LED2", "VOUT1", "VOUTLDO1", "VSYS", "VOUTLDO2", "VOUT2", "GND",
)


def check_pmic(nets):
    expected = {}
    for pin, net in enumerate(PMIC_NETS, 1):
        if net.startswith("/"):
            net = "/Battery and regulators" + net
        elif net.startswith("NC:"):
            net = f"unconnected-(U2-{net[3:]}-Pad{pin})"
            if nets.get(net) != {f"U2.{pin}"}:
                raise ValueError(f"U2.{pin} must be a marked, unused pin")
        expected[f"U2.{pin}"] = net
    actual = {pin: name for name, pins in nets.items() for pin in pins if pin.startswith("U2.")}
    if actual != expected:
        differing = sorted(pin for pin in actual.keys() | expected.keys()
                           if actual.get(pin) != expected.get(pin))
        raise ValueError(f"QFN32 PMIC net mismatch at {', '.join(differing)}")


# Fanstel BM20BC pads (BM20C Product Specifications Ver 1.00, pin table). Pad -> module function.
MODULE = dict(item.split("=") for item in (
    "A1=GND A2=NC A3=P0.06 A4=NC A5=P0.00 A6=P0.02 A7=P3.03 A8=P1.02 A9=GND "
    "B1=GND B2=P2.01 B3=P2.00 B4=P2.03 B5=P2.04 B6=P2.05 B7=GND B8=VDD B9=GND "
    "C1=GND C2=P0.04 C3=P3.04 C4=P1.01 C5=P1.03 C6=NC C7=VDD C8=VDD C9=P3.07 "
    "D1=GND D2=P0.01 D3=P0.08 D4=P3.08 D5=P3.11 D6=P2.10 D7=P3.02 D8=P3.06 D9=P0.05 "
    "E1=GND E2=P2.02 E3=P0.09 E4=P0.07 E5=P2.07 E6=P3.01 E7=P0.03 E8=P1.25 E9=P1.16 "
    "F1=GND F2=P1.15 F3=P1.14 F4=P1.04 F5=P2.06 F6=P1.05 F7=P1.29 F8=P1.17 F9=P1.18 "
    "G1=GND G2=RESET G3=P1.28 G4=P1.07 G5=P1.24 G6=DN G7=DP G8=P1.08 G9=P1.19 "
    "H1=GND H2=P3.05 H3=P1.13 H4=P1.11 H5=P1.22 H6=P1.23 H7=VBUS H8=GND H9=P1.09 "
    "J1=GND J2=P3.12 J3=SWDIO J4=P1.10 J5=P1.30 J6=P2.09 J7=P1.00 J8=P1.27 J9=P1.26 "
    "K1=GND K2=P3.10 K3=SWDCLK K4=P1.12 K5=P3.00 K6=P2.08 K7=P3.09 K8=P1.06 K9=P1.31").split())
# Clock-capable GPIOs (Nordic nRF54LM20 pin table). SPI and I2C clocks must use one of them.
CLOCK_PINS = set("P0.03 P0.04 P0.06 P0.07 P1.03 P1.04 P1.07 P1.13 P1.14 P1.17 P1.18 P1.23 P1.24 "
                 "P2.01 P2.06 P3.03 P3.04".split())
# Each serial bus must keep its clock and data on one GPIO port.
BUSES = {"I2C": ("I2C_SCL", "I2C_SDA"), "ADC SPI": ("ADC_SCK", "ADC_MOSI", "ADC_MISO"),
         "pod SPI": ("SPI_SCK", "SPI_MOSI", "SPI_MISO"), "storage SPI": ("AUX_SCK", "AUX_MOSI", "AUX_MISO")}
# Port 2 has no interrupt (GPIOTE) instance, so interrupt inputs must be on ports 0, 1 or 3.
INTERRUPTS = ("ADC_DRDY", "INT_PMIC", "INT_POD", "INT_PPG", "IMU_INT")
REMOVED = ("AE1", "X1", "X2", "L1", "L2", "L3", "L4", "FB1", "R2", "C3", "C4", "C5", "C6", "C7", "C8",
           "C9", "C10", "C11")


def check_module(nets, counts):
    """Every module pad is accounted for, and the GPIO choice follows Nordic's port rules."""
    pad_net = {pin[3:]: name for name, pins in nets.items() for pin in pins if pin.startswith("U1.")}
    if set(pad_net) != set(MODULE):
        raise ValueError(f"module pads differ: {sorted(set(pad_net) ^ set(MODULE))}")
    gpio_of = {}
    for pad, function in MODULE.items():
        net = pad_net[pad]
        unused = net.startswith("unconnected-(U1-")
        if function == "GND" and net != "GND" or function == "VDD" and net != "/VDD_MOD":
            raise ValueError(f"U1.{pad} ({function}) is on {net}")
        if function == "NC" and not unused:
            raise ValueError(f"U1.{pad} is a no-connect pad but is on {net}")
        if function.startswith("P") and function[1].isdigit() and not unused:
            gpio_of[net] = function
        counts["module pads"] += 1
    if len(gpio_of) != 28:
        raise ValueError(f"expected 28 GPIO signals on the module, found {len(gpio_of)}")
    for bus, signals in BUSES.items():
        ports = {gpio_of[s][:2] for s in signals}
        if len(ports) != 1:
            raise ValueError(f"{bus} spans ports {sorted(ports)}")
        if gpio_of[signals[0]] not in CLOCK_PINS:
            raise ValueError(f"{bus} clock {signals[0]} is on {gpio_of[signals[0]]}, not a clock pin")
        counts["module bus rules"] += 1
    if gpio_of["I2C_SCL"][:2] != "P0" or gpio_of["AUX_SCK"][:2] != "P2":
        raise ValueError("I2C belongs on port 0 and the storage bus on port 2")
    for signal in INTERRUPTS:
        if gpio_of[signal].startswith("P2"):
            raise ValueError(f"{signal} is on {gpio_of[signal]}; port 2 has no interrupts")
        counts["module bus rules"] += 1


def check_connections(netlist):
    nets, parts = netlist
    counts = Counter()

    def require(group, name, pins, *, exact=True):
        expected = {ball(p) for p in pins.split()}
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

    # Each ADC takes its eight channels in reverse order (CH1 on IN8 ... CH8 on IN1, and CH9 on
    # U4's IN8 ... CH16 on IN1). The reversal matches J2's pin order to the BGA's ball rows, so the
    # input lines on the side board do not cross. Firmware maps ADC channels back to electrodes.
    for index in range(16):
        for side, polarity in enumerate("PN"):
            connector = (2, 11, 21, 30)[index // 4] + 2 * (index % 4) + side
            adc_input = 8 - index % 8
            # Two channels share one 4-resistor array (RN201 = CH1 and CH2, ... RN208 = CH15 and
            # CH16). Unit u joins electrode-side pin u to ADC-side pin 9 - u: P then N of the odd
            # channel on units 4 and 3, P then N of the even channel on units 2 and 1. On the underside
            # footprint, turned 180 degrees, units 4 to 1 then run top to bottom on both sides.
            array = f"RN{201 + index // 2}"
            unit = (4 if index % 2 == 0 else 2) - side
            adc = f"U{3 + index // 8}"
            pin = BALL[16 - 2 * (adc_input - 1) - side]
            require("electrode connections", f"CH{index + 1}_{polarity}", f"J2.{connector} {array}.{unit}")
            adc_net = f"Net-({adc}-IN{adc_input}{polarity})"
            require("electrode connections", adc_net, f"{array}.{9 - unit} {adc}.{pin}")
            if side == 0 and index % 2 == 0:
                value(array, "10 kR x4")

    # U8 selects one pod only while its active-high enable is asserted.
    # Outputs Y0..Y5 go to the original six cable contacts. Y6 and Y7 are unused.
    for index, device in enumerate(("PRESS1", "PRESS2", "PRESS3", "PRESS4", "ACC1", "ACC2")):
        require("pod selects", "CS_" + device, f"J2.{47 + index} U8.{15 - index} R{311 + index}.2")
    for signal, mcu_pin, decoder_pin, pull in (
        ("A", "E8", 1, 318), ("B", "F8", 2, 319), ("C", "G8", 3, 320), ("EN", "H9", 6, 321)
    ):
        require("pod decoder", "POD_SEL_" + signal, f"U1.{mcu_pin} U8.{decoder_pin} R{pull}.1")
        value(f"R{pull}", "47 kR")
    require("pod decoder", "GND", "U8.4 U8.5 U8.8 C306.2 R318.2 R319.2 R320.2 R321.2", exact=False)
    require("pod decoder", "VOUTLDO1", "U8.16 C306.1 R311.1 R312.1 R313.1 R314.1 R315.1 R316.1",
            exact=False)
    for pin, function in ((7, "O7"), (9, "O6")):
        require("pod decoder", f"unconnected-(U8-{function}-Pad{pin})", f"U8.{pin}")
    check_module(nets, counts)
    value("U8", "SN74LVC138ADGVR")
    value("C306", "100 nF")
    for name, pins in CONTROLS.items():
        require("control nets", name, pins)
    for name, pins in SUPPLIES.items():
        require("supply and RF nets", name, pins, exact=False)
    for ref in REMOVED:
        if ref in parts:
            raise ValueError(f"{ref} only served the bare chip and must be gone")
    value("U1", "BM20BC")
    # Fanstel's supply note: a ferrite in series and at least 47 uF at the module's VDD pads.
    # R3 (0.33 ohm) in series damps the resonance of FB2 with C13, C1 and C2 near 41 kHz
    # (sim/rev_d/module_supply.cir). The chain is VOUT1, R3, FB2, VDD_MOD.
    value("FB2", "120R@100MHz 2A")
    value("R3", "0.33R")
    require("module supply filter", "Net-(FB2-Pad1)", "R3.2 FB2.1")
    require("module supply filter", "/VDD_MOD", "U1.B8 U1.C7 U1.C8 C1.2 C2.1 C13.2 FB2.2")
    if "R3.1" not in nets["VOUT1"] or parts["R3"].findtext("footprint") != "Resistor_SMD:R_0402_1005Metric":
        raise ValueError("R3 must be an 0402 resistor fed from VOUT1")
    if parts["C13"].findtext("footprint") != "Capacitor_SMD:C_0805_2012Metric":
        raise ValueError("C13 must be the 47 uF 0805 capacitor")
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
        "U1": "Devkit:Fanstel_BM20BC",
        "SW1": "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A",
    }.items():
        actual = parts[ref].findtext("footprint")
        if actual != expected:
            raise ValueError(f"{ref}: expected footprint {expected}, found {actual}")
    return counts


def check_erc(report, allow_adc_warnings):
    # ADS1298 unused GPIOs go to DGND, and unused pace/test pins go to AVDD.
    # Also check the real rail names above so the power flags alone cannot mask a miswire.
    allowed = {
        frozenset((f"{adc}.{BALL[pin]}", "#FLG011.1" if pin in (17, 18) else "#FLG02.1"))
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
            if (allow_adc_warnings and finding["severity"] == "warning" and finding["type"] == "pin_to_pin"
                    and len(finding["items"]) == 2 and frozenset(ends) in allowed):
                warnings += 1
            else:
                raise ValueError(f"ERC {sheet['path']}: {finding}")
    return warnings


def test_swapped_polarity(netlist):
    """Mutate a copy only: exercise the same check against a known bad circuit."""
    nets, parts = netlist
    swapped = {}
    for name, pins in nets.items():
        swap = {ball("U3.15"): ball("U3.16"), ball("U3.16"): ball("U3.15")}
        swapped[name] = {swap.get(p, p) for p in pins}
    try:
        check_connections((swapped, parts))
    except ValueError as error:
        if "Net-(U3-IN1P)" in str(error) and ball("U3.16") in str(error):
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
        "U1": (104.6, 92.25, 0, "top"),    # module with its antenna end on the proximal board edge
        "J3": (85.1, 99.65, 90, "bottom"),  # joint connector at the hinge edge, unchanged
        "J1": (115.8, 112.2, 90, "top"),   # the cell's three wires at the right edge
    }
    for index in range(4):
        anchors[f"TP{index + 1}"] = (round(86.8 + 2.54 * index, 2), 87.7, 0, "bottom")
    for ref, expected in anchors.items():
        row = footprints[ref]
        actual = (float(row["PosX"]), -float(row["PosY"]), float(row["Rot"]) % 360, row["Side"])
        if actual != expected:
            raise ValueError(f"{ref}: mechanical anchor moved, expected {expected}, found {actual}")
    return len(anchors)


def export(schematic, directory, name):
    xml = Path(directory) / f"{name}.xml"
    erc = Path(directory) / f"{name}_erc.json"
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                    "-o", str(xml), str(schematic)], check=True)
    subprocess.run(["kicad-cli", "sch", "erc", "--format", "json",
                    "-o", str(erc), str(schematic)], check=True)
    return read_netlist(ET.parse(xml).getroot()), json.loads(erc.read_text())


def main():
    with tempfile.TemporaryDirectory() as directory:
        centre, centre_erc = export(SCHEMATIC, directory, "centre")
        side, side_erc = export(SIDE_SCHEMATIC, directory, "side")
        check_pmic(centre[0])
        print("U2 QFN32 verified: 27 connected pads and 6 explicit no-connects.")
        netlist = join_boards(centre, side)
        counts = check_connections(netlist)
        check_erc(centre_erc, allow_adc_warnings=False)
        reviewed = check_erc(side_erc, allow_adc_warnings=True)
        anchors = check_board_anchors(directory)
        test_swapped_polarity(netlist)
        print(f"PASS: joint J3/J4 checked on {len(JOINT)} contacts, {sum(counts.values())} electrical assertions, "
              f"all footprints assigned, {anchors} centre board anchors.")
        print(", ".join(f"{count} {name}" for name, count in counts.items()))
        print(f"ERC: {reviewed} reviewed ADC warnings. Deliberately swapped ADC pins detected.")


if __name__ == "__main__":
    main()
