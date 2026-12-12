"""flex_d_params.py - shared numbers of the rev D electrode flex (boards/neurband_d_flex).

Frames. The flex is drawn unrolled and seen from its skin face (KiCad F.Cu). d runs along the strip
from the tip of the J2 tail. Y is the module's along-arm coordinate, positive toward the elbow.
KiCad x = X0 + d and KiCad y = Y0 + Y, so the elbow side is DOWN on the screen. This is the afe
board's top view turned by 180 degrees with no mirroring: at J2 the skin face of the flex looks up.
The J2 contacts are on the other face (B.Cu), because J2 is a lower-contact connector.
"""
X0, Y0 = 20.0, 60.0

# J2 mating tail, from the CAX-AFE03-xxXMB-1.0H customer drawing ("RECOMMENDED FPC/FFC DIMENSION")
N_PINS = 61
PIN_PITCH = 0.30
TAIL_W = N_PINS * PIN_PITCH + 0.3          # 18.6 +/- 0.05
FINGER_W = 0.30                            # +/- 0.02 (drawing), +/- 0.03 on the outer pair
ODD_ROW = (0.30, 1.00)                     # tip row, circuits 1, 3 ... 61: distance from the tip
EVEN_ROW = (1.10, 2.10)                    # second row, circuits 2, 4 ... 60
EXPOSED = 2.5                              # bare length from the tip
STIFF_MIN = 3.5                            # stiffened length the drawing asks for
TAIL_T = "0.20 +/- 0.03"                   # finished thickness at the contacts
PIN1_Y = 9.0                               # circuit 1 is at the elbow end: afe J2 pad 1 at KiCad y 91.0, centre 100.0


def pin_y(n):
    return PIN1_Y - PIN_PITCH * (n - 1)


# electrodes
N_PODS = 16
PITCH = 9.5
# Root, confirmed by the parent thread on 12 Dec 2026 as the common drawing dimension for M, L and XL:
# the seated tail tip is nominally 4.40 mm inside the outer face of the EMG shell's wall, and pod 1's centre
# is 22.50 mm past that face, so 26.90 mm from the tail tip. The afe footprint and the CAX section A-A put
# the seated tip between 4.40 and 4.80 mm (wall face x 61.5, actuator lip x 63.7, lip to FPC stop 2.53 mm).
# At 4.80 mm the path left is 22.10 mm, with length margins of 1.42 (M), 0.15 (L) and 0.23 mm (XL).
# To translate the whole band, change these two numbers only.
TIP_INSET = 4.40
TIP_INSET_RANGE = (4.40, 4.80)
WALL_TO_POD1 = 22.50
ROOT_D = TIP_INSET + WALL_TO_POD1          # tail tip to pod 1 centre
POD1_D = ROOT_D
TAPER_START = TIP_INSET + 5.0              # the tail keeps its 18.6 mm width to here (case station 8.5)
BODY_START = POD1_D - 3.55                 # full 30 mm width from here (case station 21.95)
# Bends round the wall. Case thread, band_fit.json, 12 Dec 2026: the lower bend ends at 19.08 (M), 19.15 (L)
# and 19.25 mm (XL) nominally. Add 0.40 mm for the deepest seat, 0.30 mm for print and peg tolerance and
# 0.50 mm for the length over which the flex relaxes onto the skin: bent flex can reach 20.45 mm.
# No part of a via land may lie before NO_VIA_END. With a 0.55 mm land the earliest via centre is 20.775 mm,
# and the layout uses 21.0 mm or more.
NO_VIA_END = 20.5
NO_VIA = (0.0, NO_VIA_END)                 # the whole tail and both bends: tracks only
VIA_D, VIA_DRILL = 0.55, 0.30
FIRST_VIA_D = 21.0                         # earliest via centre used, measured from the tail tip
FAN_START = 13.0                           # the tail lines leave their 0.3 mm pitch here, between the two bends
NOTCH_COPPER_Y = 8.75                      # no copper on any layer beyond this along the notch flat
HINGE_LINKS = ((2, 3), (7, 8))             # links that flex at the module hinges: tracks only, no vias
NOTCH = (15.5, 60.5, 2.5, 1.0)             # proximal notch: flat from pod 1 centre +15.5 to +60.5 at TRIM_Y, blend length outside, corner radius
ROW_Y = {"P": -14.5, "B": -4.5, "N": 5.5}  # approved pad rows (4.5 mm toward the hand)
PAD_D = 6.5
PAD_OPEN = 6.3                             # coverlay opening, 0.1 mm over the pad edge all round
POD_W = 7.0                                # stiff width of a pod: vias only inside it on the strap
BODY_Y = (-19.5, 10.5)                     # 30 mm wide body
TRIM_Y = 9.2                               # proximal outline under the centre shell
LANE_A = -9.5                              # between the P row and the bias row
LANE_B = 0.5                               # between the bias row and the N row


def pod_d(n):
    return POD1_D + (n - 1) * PITCH


# sensor lands: seven pads on B.Cu in lane A of pods 10 to 16
SENSOR = {10: ("SPI", "CS_PRESS1"), 11: ("SPI", "CS_ACC1"), 12: ("SPI", "CS_PRESS2"), 13: ("PPG", None),
          14: ("SPI", "CS_PRESS3"), 15: ("SPI", "CS_ACC2"), 16: ("SPI", "CS_PRESS4")}
SENSOR_PART = {10: "BMP581", 12: "BMP581", 14: "BMP581", 16: "BMP581", 11: "LIS2DW12", 15: "LIS2DW12", 13: "MAXM86161"}
TAB_PITCH = 0.8
TAB_PAD = (0.5, 0.9)
TAB_SPI = ["DGND", None, "SPI_SCK", "SPI_MOSI", "SPI_MISO", "INT_POD", "VDD_POD"]      # pad 2 is the pod's own select
TAB_PPG = ["DGND", "INT_PPG", "I2C_SCL", "I2C_SDA", "VDD_POD", "VLED", "DGND"]

# J2 pin list (docs/rev_d/devkit_interfaces.md section 1). AGND and DGND stay separate on the flex
# and meet only on the side board, where both are GND.
def tail_nets():
    nets = {1: "AGND", 10: "AGND", 19: "AGND", 20: "BIAS", 29: "AGND", 38: "AGND", 39: "AGND",
            40: "DGND", 41: "VDD_POD", 42: "VLED", 43: "DGND", 44: "SPI_SCK", 45: "SPI_MOSI", 46: "SPI_MISO",
            47: "CS_PRESS1", 48: "CS_PRESS2", 49: "CS_PRESS3", 50: "CS_PRESS4", 51: "CS_ACC1", 52: "CS_ACC2",
            53: "INT_POD", 54: "DGND", 55: "I2C_SDA", 56: "I2C_SCL", 57: "INT_PPG", 58: "DGND",
            59: None, 60: None, 61: None}
    ch = 1
    for pin in list(range(2, 10)) + list(range(11, 19)) + list(range(21, 29)) + list(range(30, 38)):
        nets[pin] = f"CH{ch}_{'P' if (len([p for p in nets if isinstance(nets[p], str) and nets[p].startswith('CH')]) % 2 == 0) else 'N'}"
        if nets[pin].endswith("N"):
            ch += 1
    return nets


SIDE_BOARD_NAME = {"AGND": "GND", "DGND": "GND", "VDD_POD": "VOUTLDO1", "VLED": "VOUTLDO2"}

# Pod 13 optical tab, agreed with the pod board thread and the case thread on 12 Dec 2026
# (boards/neurband_d_pod_ppg/fit_proposal.json rev 4). Not drawn on the board yet.
# d is measured from pod 13's centre. The tab leaves the body at Y +10.5 on the side away from the tail.
PPG_TAB = {
    "d": (1.65, 4.10), "y_root": 10.5, "y_end": 17.50, "rise_y": (10.5, 13.4), "rise_radius": 2.0,
    "land_d": 2.40, "land_size": (0.9, 0.5), "land_pitch": 0.8,
    "lands": [("DGND", 13.70), ("VLED", 14.50), ("INT_PPG", 15.30), ("I2C_SCL", 16.10), ("I2C_SDA", 16.90)],
    "copper": "B.Cu only, no vias", "stiffener": "0.1 mm polyimide under the lands, skin face",
}

# Land order on the tab, land 1 nearest the body. Lands 3 to 5 are swapped against the first proposal
# (the pod board thread left their order free): the routing reaches them in this order with no crossing.
TAB_PPG5 = ["DGND", "VLED", "I2C_SDA", "I2C_SCL", "INT_PPG"]
PPG_TAB["lands"] = [("DGND", 13.70), ("VLED", 14.50), ("I2C_SDA", 15.30), ("I2C_SCL", 16.10), ("INT_PPG", 16.90)]
COPPER_UM = 12                             # the fab's 0.20 mm four-layer build is consistent with 12 um copper only
