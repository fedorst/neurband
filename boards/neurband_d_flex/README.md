# Rev D electrode flex (M, L and XL, 9.5 mm pitch)

State on 12 Dec 2026: the schematic is complete and checked. On the board all 16 electrode pairs, the bias line and the analog ground are routed and the keepouts are enforced by rule areas. The sensor bus, the pod supplies and the pod 13 tab are not routed, so 51 connections are open. Nothing here is ready to order.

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

## Board

Connections not routed: 105 before the body routing, 51 after it. DRC shows 0 rule violations and 0 parity findings, plus 17 warnings for digital lines that end at pod 8 and two ground vias that wait for their lines.

| Item | State |
|---|---|
| Outline | Tail 18.6 mm wide to 9.40 mm from the tip, taper to the 30 mm body at 23.35 mm, notch at y = +9.2 from 42.40 to 87.40 mm with 2.5 mm blends and R 1.0, 173.9 mm long |
| Pads | Rows at y = -14.5, -4.5 and +5.5, pitch 9.5 mm, pod 1 at 26.90 mm, pod 16 at 169.40 mm |
| Analog pairs | 32 of 32 lines routed. Each pair runs side by side on B.Cu. Pods 1 to 8 run between the bias and N rows, pods 9 to 16 behind the bias pads. Each line leaves the bottom of its bundle inside its own pod through one via and reaches its pad by a short F.Cu stub |
| Bias | Routed on In2, with one via beside each of the 16 middle pads |
| Analog ground | Routed. Pins 1, 19, 38 and 39 end at vias behind the bends. Pins 10 and 29 run inside the bundles as guard lines and end at vias in pods 5 and 13. All six join the In1 pour |
| In1 pours | Analog ground under both analog bundles, digital ground under the digital lane, both filled |
| Digital lines | 15 lines run on B.Cu between the P and bias rows from the tail to pod 8 and stop there. VLED, VDD_POD and two digital ground pins end at vias behind the bends |

### Rules in the board

- Vias are forbidden on all four layers from the tail tip to 20.5 mm (rule area). The case thread gives 19.25 mm for the end of the lower bend on XL, plus 0.40 mm for the deepest seat, 0.30 mm for print and peg tolerance and 0.50 mm for the length over which the flex relaxes. A via centred at 20.4 mm was flagged in a test and one at 21.0 mm was not. The earliest via in the layout is centred at 21.0 mm, so its land starts at 20.725 mm.
- Vias are forbidden in the hinge links between pods 2 and 3 and between pods 7 and 8, and in the seven strap links from pod 9 to pod 16. Tracks cross them.
- Copper is forbidden on every layer beyond y = +8.755 from 39.9 to 89.9 mm, which covers the notch flat and both blends. A test track there was flagged, and the In1 pour is cut back along it.
- Least track and gap 0.09 mm, copper to edge 0.3 mm, with two named exceptions on the tail that follow the connector drawing.

### What the editor could not do

- The stackup is not set. The board file still reads four 35 um copper layers and three 80 um dielectrics, 0.40 mm in total (GetBoardStackup). The creation call refused 0.2 mm with four layers, and this KiCad's IPC has GetBoardStackup but no command to set a stackup. The target is the fab's 0.20 mm four-layer build with 18 um copper.
- The pour cutouts behind the P and N pads are missing. A cross-layer rule (physical_clearance between those pads and zones) was accepted but the zone filler did not apply it, so the In1 pour is solid behind the pads today. The cutouts are prepared as one rule area with 32 octagons (pad plus 0.1 mm) in build/flex_d/ops_voids.json and still have to be applied.

## Still to route

1. The sensor bus is open. The four shared lines (SCK, MOSI, MISO, INT_POD) and VDD_POD need a tap at each of the six SPI pods. A tap is a through via, and each tapped net needs its own height in the 3.1 mm lane, 0.5 mm from the next. Six heights fill the lane, so the six select lines have to leave it. The order of the tail pins puts the select lines between the optical lines above and the shared lines below, which means they can leave only after the lines above them have changed layer. That takes staged layer changes under the module (allowed there), which are not drawn yet.
2. The pod 13 tab is agreed with the pod board and case threads and recorded in flex_d_params.PPG_TAB: 2.4 mm wide, on the proximal edge, five lands on B.Cu, one copper layer and no vias. The lane lands TB13 are replaced by it in the schematic and on the board.
3. VLED and digital ground to the tab along the proximal edge from pod 9, crossing from the digital lane on F.Cu between pods 8 and 9 above the In1 shield.

## Open points

- Finish the routing above, apply the pour cutouts, then run the full checks and write the fab file.
- The pressure sensor boards keep the seven lane lands for now. Their seat stays open until the single-pod seal trial is measured.
- Through vias will sit inside lands 4 and 5 and touch lands 3 and 6 of the SPI pods. Ask the fab whether it can plug them.
- Hard gold on the 48 skin pads while the fab's listed flex finish is ENIG: selective finish and masking to be confirmed with the fab.
- Finished thickness 0.20 ± 0.03 mm at the contacts: the fab lists the four-layer nominal and the tolerance, not this artwork.
- The pin 1 ground line runs 0.25 mm from the tail edge, as the connector's 0.3 mm pitch dictates. The fab lists 0.3 mm copper to edge and 0.2 mm for contact pads.
- Stackup in the board file (0.20 mm, 12 µm copper).
- Size S is deferred until the 9.5 mm flex has been tested.
