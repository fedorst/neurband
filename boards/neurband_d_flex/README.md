# Rev D electrode flex (M, L and XL, 9.5 mm pitch)

State on 12 Dec 2026: the schematic is complete and checked. The board has its outline, all 24 footprints placed and the 58 tail lines through the bend zone. The body of the flex is not routed yet. Nothing here is ready to order.

| File | What it is |
|---|---|
| `neurband_d_flex.kicad_pro`, `.kicad_sch`, `.kicad_pcb` | The KiCad project. It is changed only through Backplane's `kicad_edit`. |
| `flex_d_params.py` | Every dimension, the J2 pin list and the sensor map. Change numbers here. |
| `gen_flex_d_lib.py` | Builds the three footprints (KiCad library tools) and the four symbols. |
| `gen_flex_d_plan.py`, `flex_d_plan.json`, `flex_d_expect.net` | The schematic capture plan and the expected netlist. The schematic is drawn from the plan. |
| `gen_flex_d_board.py` | Works out the outline and the placement, which are then applied with `kicad_edit`. |

## Frames

The board is drawn unrolled and seen from its skin face (F.Cu). KiCad x runs along the strip from the tail tip at x = 20. KiCad y is 60 plus the module's along-arm coordinate, so the elbow side is down on the screen. This is the EMG side board's top view turned by 180 degrees, with no mirroring, because at J2 the skin face of the flex looks up. The J2 contacts are on B.Cu.

## What was checked against the J2 drawing

Source: the CAX customer drawing for CAX-AFE03-xxXMB-1.0H (the "recommended FPC/FFC dimension" view and section A-A), and the placed J2 on `boards/neurband_d_afe`.

| Item | Drawing | Flex |
|---|---|---|
| Contact face | "Contacts type F: lower" | Contacts on B.Cu, the face away from the skin after the wrap |
| Tail width | N x 0.3 + 0.3 = 18.60 ± 0.05 mm | 18.60 mm |
| Thickness at the contacts | 0.20 ± 0.03 mm | Four-layer 0.20 mm build, callout carried, fab to confirm for this artwork |
| Tip row | circuits 1, 3 ... 61, pads 0.30 mm wide from 0.30 to 1.00 mm from the tip | the same |
| Second row | circuits 2, 4 ... 60, pads from 1.10 to 2.10 mm from the tip | the same |
| Bare length | 2.5 mm | 2.5 mm, one opening over the whole contact field |
| Circuit 1 | at the right, seen on the contact face with the tip up | at the proximal end, which is J2 pad 1 at KiCad y = 91.0 on the side board |
| Mouth | on the actuator side, which is the odd pad row with the two fitting nails | that row is at the side board's outer edge, so the flex enters from the wall side |

Section A-A puts the two contact crowns 0.75 mm and 1.41 mm from the FPC stop. With the tip at the stop, the first crown sits 0.45 mm inside the tip-row pad's near end and 0.25 mm inside its far end. The second crown sits 0.31 mm inside the second-row pad's near end and 0.69 mm inside its far end. The flex may therefore sit up to 0.31 mm short of the stop before the second row loses contact. Sideways, a 0.12 mm contact on a 0.30 mm pad stays fully on the pad for ± 0.09 mm. The fab's outline tolerance is ± 0.1 mm, or ± 0.05 mm on request, so the tail needs the ± 0.05 mm option.

The seated tip is 4.40 to 4.80 mm inside the outer face of the EMG shell's wall: wall face at side-board x = 61.5, actuator lip (the footprint's F.Fab front) at x = 63.7, lip to FPC stop 2.53 mm from the section (0.40 mm lip plus the printed 2.13 mm). The drawing dimension confirmed for M, L and XL is 4.40 + 22.50 = 26.90 mm from the tail tip to pod 1's centre.

## Net check

`flex_d_params.tail_nets()` was compared with the side board's exported netlist on all 61 pins. AGND and DGND on the flex are both GND on the side board, VDD_POD is VOUTLDO1 and VLED is VOUTLDO2. Pins 59, 60 and 61 are not connected on either side.

- 16 pairs: channel n is J1 pins as in `docs/rev_d/devkit_interfaces.md` and goes to pod n. Pad 1 of each triplet is P (toward the hand), pad 2 is bias, pad 3 is N (toward the elbow).
- Bias: J1 pin 20 to pad 2 of all 16 triplets.
- Returns: AGND (pins 1, 10, 19, 29, 38, 39) and DGND (pins 40, 43, 54, 58) are separate nets on the flex and meet only on the side board.
- Sensor lands, pad 1 toward the tail. SPI pods 10, 11, 12, 14, 15, 16: DGND, CS, SPI_SCK, SPI_MOSI, SPI_MISO, INT_POD, VDD_POD. Optical pod 13: DGND, INT_PPG, I2C_SCL, I2C_SDA, VDD_POD, VLED, DGND. The select lines are CS_PRESS1 (pod 10), CS_ACC1 (11), CS_PRESS2 (12), CS_PRESS3 (14), CS_ACC2 (15) and CS_PRESS4 (16).

ERC has 0 findings and the drawn netlist matches the expected one (50 nets, 155 pins).

## Board so far

- The board has four copper layers, and its stackup is still KiCad's default at 0.4 mm, which has to be set to the fab's 0.20 mm build.
- Outline: tail 18.6 mm wide to 9.40 mm from the tip, taper to the 30 mm body at 23.35 mm, body y from -19.5 to +10.5, proximal notch at y = +9.2 from 42.40 to 87.40 mm with 2.5 mm blends and R 1.0, end 4.5 mm past pod 16, which makes the flex 173.9 mm long.
- Pads: rows at y = -14.5, -4.5 and +5.5, pitch 9.5 mm, pod 1 at 26.90 mm, pod 16 at 169.40 mm.
- Tail: 58 lines run straight on B.Cu from the contacts to 19.0 mm from the tip, one copper layer through both bends, no vias.
- Rules: 0.09 mm least track and gap (the fab lists 0.075 mm for 12 µm copper), 0.3 mm copper to edge, with two named exceptions on the tail that follow the connector drawing.
- DRC: 0 rule violations, 0 parity findings, 105 connections not routed, 58 warnings for the tail lines that end at 19.0 mm.

The notch margin is as follows. The proximal pad edge is at y = +8.75 and the cut at +9.2, so 0.45 mm nominal. With ± 0.05 mm on the outline and about ± 0.075 mm layer registration the worst case is 0.325 mm, above the fab's 0.3 mm copper-to-edge limit. With the standard ± 0.1 mm outline it is 0.275 mm, which is below it. The notch needs the ± 0.05 mm outline option too. No copper on any layer is allowed past y = +8.75 inside the notch.

## Routing scheme for the body

The body routing is not drawn yet. Its scheme follows from where the pins are on the tail (digital at the distal end, channels 16 to 9 in the middle, channels 8 to 1 at the proximal end) and from keeping each pair together.

1. Root zone, 19.1 to 23.3 mm from the tip. All vias that change layer sit here, behind the bends and before pod 1.
2. Lane between the P row and the bias row: the pairs of pods 9 to 16 on F.Cu.
3. Lane between the bias row and the N row: the pairs of pods 1 to 8 on F.Cu as far as pod 8. From pod 10 on, this lane holds the sensor lands on B.Cu and the sensor bus on In2 under them. The lands are placed in the other lane today and move here.
4. In1 is the analog ground layer, left out behind the P and N pads. It lies between every F.Cu pair and the sensor bus.
5. One line of each pair has to cross its own bundle to reach its pad. For pods 1 to 8 the P line crosses on B.Cu between two pods, which is allowed under the module but not in the two hinge links. For pods 9 to 16 the P line crosses on B.Cu inside the pod and the N line crosses to its pad on F.Cu in the link, as one track along the bend axis with no via.
6. The bias line runs on In2 behind the middle pads, with one via beside each pad.
7. The sensor bus under the module runs in the distal margin on In2 and B.Cu and moves into its lane between pods 8 and 9.

## Open points

- Route the body as above, then pours, then the full checks and the fab file.
- The optical module is 1.4 mm tall and has to face the skin. It cannot look through the flex in a 3.5 mm lane that also carries the bus. Its seat is open, and so is the pressure sensor's until the seal is measured.
- Hard gold on the 48 skin pads while the fab's listed flex finish is ENIG: selective finish and masking to be confirmed with the fab.
- Finished thickness 0.20 ± 0.03 mm at the contacts: the fab lists the four-layer nominal and the tolerance, not this artwork.
- The pin 1 ground line runs 0.25 mm from the tail edge, as the connector's 0.3 mm pitch dictates. The fab lists 0.3 mm copper to edge and 0.2 mm for contact pads.
- Stackup in the board file (0.20 mm, 12 µm copper).
- Size S is deferred until the 9.5 mm flex has been tested.
