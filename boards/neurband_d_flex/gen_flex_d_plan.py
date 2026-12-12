"""gen_flex_d_plan.py - writes flex_d_plan.json (the schematic capture plan) and flex_d_expect.net.

The schematic is drawn from the plan with Backplane's kicad_edit plan_apply. Edit this script or
flex_d_params.py, run it, and apply the plan again. Run: python3 boards/neurband_d_flex/gen_flex_d_plan.py
"""
import json
from pathlib import Path

import flex_d_params as P

HERE = Path(__file__).resolve().parent
POWER = ("AGND", "DGND", "VDD_POD", "VLED")
nets = P.tail_nets()
expect = {}


def use(net, pin):
    expect.setdefault(net, []).append(pin)


def block_tail():
    left = [n for n in range(1, 62) if nets[n] not in POWER]
    right = [n for n in range(1, 62) if nets[n] in ("VDD_POD", "VLED")] + [n for n in range(1, 62) if nets[n] in ("AGND", "DGND")]
    labels, power, nc = [], [], []
    for n in left:
        if nets[n] is None:
            nc.append(f"J1.{n}")
        else:
            labels.append({"pin": f"J1.{n}", "net": nets[n]})
            use(nets[n], f"J1.{n}")
    flags, flagged = [], set()
    for i, n in enumerate(right):
        first = nets[n] not in flagged           # the first pin of each net carries its PWR_FLAG on a longer stub
        flagged.add(nets[n])
        power.append({"pin": f"J1.{n}", "net": nets[n], "stub": 14 if first else 3, "drop": 2})
        if first:
            flags.append([18 if nets[n] in ("VDD_POD", "VLED") else 23, -48 + 8 * i])
        use(nets[n], f"J1.{n}")
    return {"title": "J2 MATING TAIL (61 contacts, 0.30 mm)", "color": "blue",
            "parts": [{"ref": "J1", "lib": "neurband_d_flex:FlexTail_J2_61", "value": "Tail for CAX-AFE03-61XMB-1.0H",
                       "at": [0, 0], "fp": "neurband_d_flex:FlexTail_CAX_AFE03_61", "mpn": "none (flex artwork)"}],
            "wires": [], "power": power, "labels": labels, "nc": nc, "flags": flags}


def block_electrodes(first, last, title):
    parts, labels = [], []
    for k, pod in enumerate(range(first, last + 1)):
        col, row = k % 4, k // 4
        ref = f"E{pod}"
        parts.append({"ref": ref, "lib": "neurband_d_flex:Electrode_Triplet", "value": f"Pod {pod}",
                      "at": [col * 28, row * 14], "fp": "neurband_d_flex:Electrode_Triplet_D6.5_P10", "mpn": "none (flex artwork)"})
        for pin, net in ((1, f"CH{pod}_P"), (2, "BIAS"), (3, f"CH{pod}_N")):
            labels.append({"pin": f"{ref}.{pin}", "net": net})
            use(net, f"{ref}.{pin}")
    return {"title": title, "color": "green", "parts": parts, "wires": [], "power": [], "labels": labels, "nc": [], "flags": []}


def block_sensors():
    parts, labels, power = [], [], []
    for k, pod in enumerate(sorted(P.SENSOR)):
        kind, cs = P.SENSOR[pod]
        col, row = k % 4, k // 4
        ref = f"TB{pod}"
        names = [n or cs for n in P.TAB_SPI] if kind == "SPI" else list(P.TAB_PPG5)
        lib, fp = (("SensorLand_SPI", "SensorLand_1x07_P0.8") if kind == "SPI" else ("SensorTab_PPG", "SensorTab_PPG_1x05_P0.8"))
        parts.append({"ref": ref, "lib": f"neurband_d_flex:{lib}", "value": f"Pod {pod}: {P.SENSOR_PART[pod]} board",
                      "at": [col * 46, row * 30], "fp": f"neurband_d_flex:{fp}", "mpn": "none (flex artwork)"})
        for i, net in enumerate(names):
            pin = f"{ref}.{i + 1}"
            use(net, pin)
            if net in POWER:
                power.append({"pin": pin, "net": net, "stub": 3, "drop": 2})
            else:
                labels.append({"pin": pin, "net": net})
    return {"title": "POD SENSOR LANDS (pods 10 to 16) AND OPTICAL TAB", "color": "purple", "parts": parts, "wires": [],
            "power": power, "labels": labels, "nc": [], "flags": []}


plan = {
    "paper": "A2", "title": "Neurband rev D electrode flex", "rev": "A", "company": "neurband",
    "comments": ["16 electrode triplets, 7 pod sensor lands and the 61-contact tail for J2 on the EMG side board",
                 "Passive flex: every net is a wire from the tail to a pad. No parts are placed on it."],
    "blocks": [block_tail(), block_electrodes(1, 8, "ELECTRODES, PODS 1 TO 8 (under the module)"),
               block_electrodes(9, 16, "ELECTRODES, PODS 9 TO 16"), block_sensors()],
    "netclasses": [{"name": "EMG", "color": "green", "nets": ["CH*"]},
                   {"name": "Bias", "color": "teal", "nets": ["BIAS"]},
                   {"name": "Analog ground", "color": "grey", "nets": ["AGND"]},
                   {"name": "Pod SPI", "color": "purple", "nets": ["SPI_*", "CS_*", "INT_POD"]},
                   {"name": "Optical I2C", "color": "magenta", "nets": ["I2C_*", "INT_PPG"]},
                   {"name": "Pod supplies", "color": "red", "nets": ["VDD_POD", "VLED"]},
                   {"name": "Digital ground", "color": "brown", "nets": ["DGND"]}],
    "notes": ["1. J1 is the flex tail itself. Its pin numbers are J2's circuit numbers on the EMG side board.",
              "2. Tip row of the tail: circuits 1, 3 ... 61. Second row: 2, 4 ... 60. Contacts are on the face away from the skin.",
              "3. AGND (pins 1, 10, 19, 29, 38, 39) and DGND (40, 43, 54, 58) are not joined on the flex. They meet on the side board.",
              "4. Channel n goes to pod n. P is the pad toward the hand, N the pad toward the elbow, BIAS the middle pad.",
              "5. Pins 59, 60 and 61 are not connected.",
              "6. SPI sensor lands, pad 1 toward the tail: DGND, CS, SCK, MOSI, MISO, INT_POD, VDD_POD. Optical tab at pod 13, land 1 nearest the body: DGND, VLED, SDA, SCL, INT_PPG.",
              "7. Skin pads are hard gold. Finished thickness at the tail contacts is 0.20 +/- 0.03 mm, to be confirmed by the fab."],
}
(HERE / "flex_d_plan.json").write_text(json.dumps(plan, indent=1))
order = sorted(expect, key=lambda n: (not n.startswith("CH"), n))
(HERE / "flex_d_expect.net").write_text("".join(f"{n}: {' '.join(expect[n])}\n" for n in order))
print(len(expect), "nets,", sum(len(v) for v in expect.values()), "pins")
