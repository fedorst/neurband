# Rev D electrode flex (M, L and XL, 9.5 mm pitch)

State on 13 Dec 2026: the schematic and the board are complete and pass KiCad's checks (ERC 0, DRC 0 findings, 0 open connections, 0 parity findings). The flex is still not ready to order: the stackup in the board file is KiCad's default, and five questions to the fab and the pressure seal trial are open (see "Open points").

| File | What it is |
|---|---|
| `neurband_d_flex.kicad_pro`, `.kicad_sch`, `.kicad_pcb` | The KiCad project. It is changed only through Backplane's `kicad_edit`. |
| `flex_d_params.py` | Every dimension, the J2 pin list and the sensor map. Change numbers here. |
| `gen_flex_d_lib.py` | Builds the three footprints (KiCad library tools) and the four symbols. |
| `gen_flex_d_plan.py`, `flex_d_plan.json`, `flex_d_expect.net` | The schematic capture plan and the expected netlist. The schematic is drawn from the plan. |
| `gen_flex_d_board.py` | Works out the outline and the placement, which are then applied with `kicad_edit`. |
| `gen_flex_d_route.py`, `gen_flex_d_digital.py` | Work out the rule areas and every track and via (analog side, then digital side and the optical tab). The op lists they write to `build/flex_d/` are applied with `kicad_edit`. |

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
- Sensor lands, pad 1 toward the tail. SPI pods 10, 11, 12, 14, 15, 16: DGND, CS, SPI_SCK, SPI_MOSI, SPI_MISO, INT_POD, VDD_POD. Optical tab at pod 13, land 1 nearest the body: DGND, VLED, I2C_SDA, I2C_SCL, INT_PPG. VDD_POD does not go to pod 13. The select lines are CS_PRESS1 (pod 10), CS_ACC1 (11), CS_PRESS2 (12), CS_PRESS3 (14), CS_ACC2 (15) and CS_PRESS4 (16).

ERC has 0 findings and the drawn netlist matches the expected one (50 nets, 153 pins).

## Board

Connections not routed: 105 at the start, 51 after the analog routing, 0 now. The board has 431 track segments and 118 vias.

| Item | State |
|---|---|
| Outline | Tail 18.6 mm wide to 9.40 mm from the tip, taper to the 30 mm body at 23.35 mm, notch at y = +9.2 from 42.40 to 87.40 mm with 2.5 mm blends and R 1.0, optical tab at pod 13, 173.9 mm long |
| Pads | Rows at y = -14.5, -4.5 and +5.5, pitch 9.5 mm, pod 1 at 26.90 mm, pod 16 at 169.40 mm |
| Analog pairs | Each pair runs side by side on B.Cu. Pods 1 to 8 run between the bias and N rows, pods 9 to 16 behind the bias pads. Each line leaves the bottom of its bundle inside its own pod through one via and reaches its pad by a short F.Cu stub. Lines are 33 mm (pod 1) to 181 mm (pod 16) long |
| Bias | In2, with one via beside each of the 16 middle pads |
| Analog ground | Pins 1, 19, 38 and 39 end at vias behind the bends. Pins 10 and 29 run inside the bundles as guard lines and end at vias in pods 5 and 13. All join the In1 pour under both analog bundles |
| Digital ground | Pins 40, 43, 54 and 58 join an In1 pour under the digital lane. Each SPI pod has a ground via beside land 1 |
| Shared bus | INT_POD, SCK, MOSI, MISO and VDD_POD run as five In2 rows between the P and bias rows, 0.5 mm apart, and each has one through via at each of the six SPI pods |
| Selects | The four pressure selects run on B.Cu in the distal margin and come down beside their pod with no via. The two accelerometer selects run on In2 in the same margin and use one via inside their pod |
| Optical lines | VLED runs on In1 in the distal margin, SDA, SCL and INT_PPG on In1 in the lane. Between pods 8 and 9 all four and a ground line cross to the proximal edge on F.Cu, above the analog ground pour, and continue on B.Cu to the tab |
| Optical tab | d +1.65 to +4.10 from pod 13's centre, y +10.5 to +17.5, five lands on B.Cu at d +2.40 and y 13.70 to 16.90 (ground, VLED, SDA, SCL, INT_PPG), copper on B.Cu only, no via |
| In1 pours | Analog ground and digital ground, both filled, cut out behind the 32 P and N pads (pad plus 0.1 mm) |

Layer changes of the digital lines sit in the links between pods 1 and 2, 3 and 4, and 8 and 9. All three are under the module and are not hinges.

### Measured on the saved board

- Earliest via: land edge at 20.725 mm from the tip (centre 21.0 mm). The limit is 20.5 mm.
- Notch, 39.9 to 89.9 mm from the tip: no track or via lies beyond y = +3.975. The pour ends at y = +8.745. The pad edge and the limit are at +8.750.
- VLED loop for the optical board, computed from the routed track lengths and widths for 12 um copper, which is an assumption until the fab states the copper of its 0.20 mm build: VLED track from the J2 contact to tab land 2 is 0.91 ohm (1.17 ohm before it was widened on 13 Dec), ground track from the In1 pour to tab land 1 is 0.44 ohm, the four tail ground lines in parallel are 0.09 ohm and the pour between them about 0.01 ohm. The loop is about 1.45 ohm (1.71 ohm before), which is 0.18 V at 124 mA and 0.045 V at 31 mA. With 18 um copper every figure is two thirds of that. The pod board thread asked for 1.0 ohm or less. That is not reached with 12 um copper, because the 45 mm along the proximal edge is 1.25 mm wide in total and is full.
- SDA, SCL and INT_PPG: 2.5 ohm each with 12 um copper.
- In each pair the P line is up to 11.7 mm longer than the N line, because the P line crosses to the far pad row on F.Cu. Over the In1 pour that is about 1 to 2 pF more on P than on N.
- The tab has copper on B.Cu only and no via.

### Rules in the board

- Vias are forbidden on all four layers from the tail tip to 20.5 mm (rule area). The case thread gives 19.25 mm for the end of the lower bend on XL, plus 0.40 mm for the deepest seat, 0.30 mm for print and peg tolerance and 0.50 mm for the length over which the flex relaxes. A via centred at 20.4 mm was flagged in a test and one at 21.0 mm was not.
- Vias are forbidden in the hinge links between pods 2 and 3 and between pods 7 and 8, and in the seven strap links from pod 9 to pod 16. Tracks cross them.
- Copper is forbidden on every layer beyond y = +8.745 from 39.9 to 89.9 mm, which covers the notch flat and both blends. A test track there was flagged.
- The In1 pours are kept out from behind the P and N pads by a rule area with 32 octagons.
- Least track and gap 0.09 mm, copper to edge 0.3 mm, with three named exceptions: the tail contacts and the pin 1 ground line, which follow the connector drawing, and the tab lands, which are 0.27 mm from the tab's end corner.

### What the editor could not do

- The stackup is not set. The board file still reads four 35 um copper layers and three 80 um dielectrics, 0.40 mm in total (GetBoardStackup). The creation call refused 0.2 mm with four layers, and this KiCad's IPC has GetBoardStackup but no command to set a stackup. The fab file must state the build: 0.20 mm, four layers.
- A cross-layer clearance rule between the P and N pads and the pours was accepted but the zone filler did not apply it. The rule area with 32 octagons does that job.

### Copper thickness

The fab lists 12, 18 and 35 um copper for four-layer flex and 0.20 mm as the thinnest four-layer build, but no stack table per thickness. Four 18 um layers, three 25 um films with their adhesive and two cover films add up to about 0.23 mm, and four 12 um layers to about 0.21 mm. The resistance figures and the 0.09 mm track rule are therefore worked out for 12 um copper as the more likely case. This is an estimate from nominal thicknesses and not a confirmed stack. The 0.09 mm track and gap is inside the fab's limit for 12 um (0.075 mm). The fab has to confirm the copper of its 0.20 mm build.

## Open points

- Fab: hard gold on the 48 skin pads, while its listed flex finish is ENIG.
- Fab: finished thickness 0.20 +/- 0.03 mm at the tail contacts for this artwork, and the copper thickness of that build.
- Fab: the five optical tab lands are 0.27 mm from the tab's end corner, where the fab lists 0.3 mm copper to edge. The pod board fixes their position.
- Fab: the pin 1 ground line runs 0.25 mm from the tail edge, as the connector's 0.3 mm pitch dictates. The fab lists 0.3 mm copper to edge and 0.2 mm for contact pads.
- Fab: through vias sit inside lands 4 and 5 and touch lands 3 and 6 of the six SPI pods. Ask whether it can plug them.
- Fab: confirm ±0.05 mm outline tolerance on the J2 tail, antenna notch and pod 13 optical tab. The tab currently has 0.05 mm nominal clearance to the outer channel wall. A tab cut 0.05 mm outward uses that entire clearance before print and assembly tolerances.
- Stackup in the board file (see above).
- The pressure sensor boards keep the seven lane lands for now. Their seat stays open until the single-pod seal trial is measured.
- The VLED loop is about 1.45 ohm with 12 um copper, above the 1.0 ohm the optical board asked for. The pod board's firmware rule (31 mA LED range unless VSYS under load is at least 3.3 V) covers it. Lowering it further needs 18 um copper or a wider proximal edge.
- The P and N lines of a pair differ by up to 11.7 mm. Lengthening the N stubs would balance them.
- Size S is deferred until the 9.5 mm flex has been tested.
