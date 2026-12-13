# Rev D devkit electrode band (concept)

Written on 10 Dec 2026. This note proposes where the 16 electrode pods sit around the wrist under and beside the three-shell wrist module, and what the electrode flex and the pod sensor boards look like. The [M/L/XL flex KiCad project](../../boards/neurband_d_flex/README.md) implements the approved geometry. On 13 December the routed flex passed ERC, DRC and schematic parity with zero open connections. It connects 16 electrode triplets, six SPI pod interfaces and the five-land optical tab. The saved PCB still carries the editor’s 0.40 mm stackup; the target four-layer 0.20 mm flex build and exposed-tail thickness await fab confirmation.

The numbers come from [band_layout.py](../../mech/rev_d_devkit/electrode_band/band_layout.py). It imports the wrist outline from [segment_geom.py](../../mech/rev_d_devkit/segment_geom.py) and the shells from [wm_params.py](../../mech/rev_d_devkit/wrist_module/wm_params.py), and it writes [band_layout.md](../../mech/rev_d_devkit/electrode_band/band_layout.md) with one table per wrist size, [band_layout.json](../../mech/rev_d_devkit/electrode_band/band_layout.json) and the figures below.

## Terms

- A pod is one electrode position on the band. It has three gold pads in a row along the arm. The outer two (P and N) are one EMG channel, and the middle pad carries the bias voltage that keeps the amplifiers in range.
- The flex is a thin bendable circuit board made of polyimide film and copper. Here it carries the pads and the wires from the pads to the connector J2.
- A stiffener is a piece of plain board material glued to a flex where it has to stay flat.
- The pitch is the distance from one pod's centre to the next, measured along the skin.
- The room is the distance from the skin to the underside of the shell above it.

## Summary

1. The module covers 78 to 82 mm of skin on every wrist size, measured between the outer walls of the two side shells. Pods 1 to 9 lie under it on every size, and on size S pod 10 does too. The other six or seven sit on the strap. A pod counts as under the module when any part of its pads is under a shell.
2. Under the module the shells carry the pads. Where the room is 1.3 mm or less, the flex is glued to the shell's underside with a foam dot behind each pad. Where the room is larger, a soft printed spacer fills it. Each pod on the strap has its own printed body, as in rev C.
3. The chain runs one way round the wrist. Pod 1 is under the EMG shell beside J2, and pod 16 is the free end beside the EMG shell's strap lug. The flex is then one straight strip with no branches. At a 9.5 mm pitch it is 173.9 mm long and 30 mm wide.
4. One flex with a 9.5 mm pitch fits sizes M, L and XL. Size S needs its own flex with an 8.2 mm pitch, and that one is at the limit of what the flex can bend.
5. No arrangement keeps the sensor pods named in the original J2 pin table (2, 7, 11, 14, 1, 16 and 9). The proposal moves all seven sensors to pods 10 to 16. Those are on the strap on sizes M, L and XL. On size S pod 10 sits under the battery shell's outer wall, where the room is 3.8 mm and its pressure board needs 2.4 mm when the shell serves as its cover (2.8 mm with a separate cover). The boards do not change, because the nets are named by sensor and the pod numbers appear only in the documentation.
6. The proximal pad row under the centre shell lies under the radio module's antenna area and over the four holes for the charge clip. The proposal shifts the three pad rows 4.5 mm toward the hand to clear both.

![Size M cross-section](../../mech/rev_d_devkit/electrode_band/renders/band_xsec_M.png)

## 1. Pod positions

Arc position is measured along the skin from the top of the wrist, positive toward the battery shell. Pod 1 sits 4.25 mm inside the EMG shell's outer wall, and each next pod is one pitch further on.

| Size | Wrist | Pitch | Under the EMG shell | Under the hinges and the centre shell | Under the battery shell | On the strap | Skin left clear at the closure |
|---|---|---|---|---|---|---|---|
| S | 142 mm | 8.2 mm | pods 1, 2 | pods 3 to 8 | pods 9, 10 | pods 11 to 16 | 8.4 mm |
| M | 162 mm | 9.5 mm | pods 1, 2 | pods 3 to 7 | pods 8, 9 | pods 10 to 16 | 8.4 mm |
| L | 176 mm | 9.5 mm | pods 1, 2 | pods 3 to 7 | pods 8, 9 | pods 10 to 16 | 22.3 mm |
| XL | 191 mm | 9.5 mm | pods 1, 2 | pods 3 to 7 | pods 8, 9 | pods 10 to 16 | 37.8 mm |

On every size one pod falls under or beside each hinge barrel. A pad stays clear of a hinge only if its centre is outside a zone about 12 mm wide, which is an estimate from the room figures. The pitch is 9.5 mm, so no placement avoids both hinges.

### Hinges on the first devkit

Both joints lock at the fitted angles for M, L or XL before the pad regions are bonded. The wearer opens the strap to put the band on. The 3.0 mm spans between pods 2–3 and 7–8 would have to bridge 8.2 and 9.3 mm respectively on a flattened M module. Even at the worn angle the reported pad-edge chord is 3.01 mm. The design still needs a measured bond-edge allowance and a check of tension and minimum bend radius over the play in the locks.

### How the pads reach the skin

The gold electrode is on the skin face of the continuous 0.20 mm flex. Compliant backing supports the pad-bearing area from behind. At a 0.75 mm worn gap, 0.55 mm is available for compressed backing and adhesive combined. A spacer takes up larger gaps. The flex follows a smooth path between pads. Contact pressure needs a physical measurement.

| Where | Room over the four sizes | What carries the pads |
|---|---|---|
| Middle of the centre shell (pods 4 to 6) | 0.75 to 1.5 mm | The flex is glued to the shell's underside. A foam dot sits behind each pad, thicker where the room is above 0.75 mm. |
| Edges of the centre shell and under the hinge barrels (pods 3 and 7, and pod 8 on size S) | 0.8 to 2.7 mm | A printed spacer in soft plastic (TPU), up to 1.7 mm thick, fixed to the centre shell. The barrel's underside is a cylinder round the hinge axis, so it stays at the same place at every fold angle, and the spacer can reach under it. |
| Lowest part of each side shell (pods 2 and 8, and pod 9 on size S) | 0.76 to 1.8 mm | The flex is glued to the shell's underside, with a thin spacer at the pad edge where the room passes 1.3 mm. |
| Outer end of each side shell (pods 1 and 9, and pod 10 on size S) | 1.4 to 6.1 mm across one pod | A wedge-shaped printed spacer, 0.65 to 5.3 mm thick, fixed to the side shell. The last pod under the battery shell reaches under its strap lug. |
| Strap (pods 10 to 16, or 11 to 16 on size S) | open | A printed pod body 4.9 mm tall on the strap, as in rev C. |

The spacers are small printed parts and differ by size. A spacer thinner than 0.6 mm does not print, so each spacer ends where it would be thinner, and a thicker foam dot takes up the rest. The room under the EMG hinge barrel is 3.28 mm on size S and 1.65 mm on size XL ([fit_report.json](../../mech/rev_d_devkit/wrist_module/fit_report.json)), so one spacer shape cannot serve all four sizes. Sizes M, L and XL are within 0.5 mm of each other at pods 1 to 6 and differ by 1.2 mm at pod 7. The table per size in band_layout.md lists the spacer thickness at both edges of every pad.

A sprung carrier was considered and left out. It needs moving parts in 1 to 3 mm of height, and the foam dots already give 0.35 mm of travel.

### Changes to the shells

1. On every shell, retain at least 1.0 mm of wall measured normal to the surface. A 0.25 mm cut into the existing 1.05 mm floor would leave only 0.80 mm even on a flat. Keep the floors intact and form the 0.25 mm seat with lips on the printed spacers. Where the backing bonds directly to the shell, a 0.05 mm bond line leaves 0.50 mm of compressed backing at the tightest point.
2. Provide fixing points for the centre hinge spacers and the side wedge spacers. Keep the 20 mm strap and lug openings on the module centreline; each strap sleeve is 4.5 mm proximal of the pad centre.
3. The flex comes down through the opening of the EMG shell's strap lug, as the enlarged figure shows. The strap then needs a second opening further out. The first 8.3 mm lug with two openings leaves 6.9 mm of clear skin at the M closure against the 8.0 mm design minimum. Its 13.0 mm straight pod-body-to-bar clearance measures a different distance. The revised 7.7 mm lug raises the strap bar by 2.85 mm. Its nominal M closure is 8.35 mm and its straight pod-body-to-bar clearance is 15.9 mm. The tables use the raised lug. On M the first tolerance estimate gives 7.95 mm using skin-arc pitch and 8.48 mm when the neutral-line pitch correction is included. Check the actual pod 16 and bar positions in the assembled tolerance cases before counting that correction.
4. The four clip holes in the centre shell's floor stay open. The shifted pad rows clear them by 2.45 mm.

![The flex at the EMG shell's outer wall](../../mech/rev_d_devkit/electrode_band/renders/band_root_M.png)

### Pad rows against the antenna and the clip holes

The pad rows in the earlier concept sit at 10 mm proximal, 0 and 10 mm distal of the band's centre line. With the band centred on the module, the proximal pads under the centre shell reach 13.25 mm from the centre line. The antenna area of the centre board starts at 9.35 mm, and the clip holes are at 12.3 mm. Gold pads and flex copper 2 mm under the antenna would reduce radio range, and pads over the clip holes would block the charge clip.

Shifting all three rows 4.5 mm toward the hand puts the proximal pad edge at 8.75 mm, which is 0.6 mm outside the antenna area. The distal pad edge then reaches 0.6 mm beyond the shell's distal end, and the flex 2.35 mm beyond it. The proximal edge of the 30 mm flex is then at 10.5 mm. That is 1.15 mm inside the antenna area and 0.7 mm from the clip holes. The flex carries no copper past the pad edge there, and the proximal flex edge is to be cut back to y = +9.2 mm across the centre shell, leaving 0.45 mm to the pad copper before tolerances. Measured along the flat flex from the centre of pod 1, the constant-width cutback runs from +15.5 to +60.5 mm. A 2.5 mm blend lies outside each end, with 1.0 mm corner radii.

Copper on every layer, including filled zones, must end at or distal of y = +8.75 mm along the flat of the notch. Check the rounded transitions against the antenna and clip clearances as well.

## 2. Sizes

The fit model calculates the largest pitch that still leaves 8 mm for the closure on each size. The pitch comparison below uses the raised strap bar.

| Flex pitch | Size S | Size M | Size L | Size XL |
|---|---|---|---|---|
| 8.2 mm | 8.4 mm clear | 27.9 mm clear | 41.8 mm clear | 57.3 mm clear |
| 9.5 mm | does not close | 8.4 mm clear | 22.3 mm clear | 37.8 mm clear |
| 10.4 mm | does not close | does not close | 8.8 mm clear | 24.3 mm clear |

The module covers nearly the same stretch of skin on every size (78.0 mm on S, 79.9 mm on M, 81.0 mm on L and 82.3 mm on XL), so one flex seats under the shells in the same way on each size. Only the uncovered stretch at the closure grows. Rev C works the same way, with one flex for 145 to 180 mm wrists and a gap of 17 to 52 mm.

The 9.5 mm flex serves sizes M, L and XL. On XL it leaves 38 mm of skin on the ulnar side without a pod, which is 20 % of the wrist. A 10.4 mm flex would cut that to 25 mm.

Size S needs the 8.2 mm flex. Between two 7.0 mm pods it leaves a flat link of only 1.2 mm, and the tightest link then bends at a 2.16 mm radius against a limit of 2.0 mm. The pads are also only 1.7 mm apart round the wrist. A size S build should wait for a test of that link on the M flex, or use narrower pads.

## 3. The flex

![The flex unrolled](../../mech/rev_d_devkit/electrode_band/renders/flex_unrolled.png)

### Outline

Unrolled, the flex is one strip. The figure shows it from outside the band, so the pads are on the far face and the J2 contacts on the near face. It starts with a tail 18.6 mm wide that goes into J2, widens to 30 mm through the straight descent and lower bend, and runs straight for 16 pods. The 9.5 mm flex is 173.9 mm long and the 8.2 mm flex is about 151 mm. The fab's largest flex is 234 × 490 mm.

### Path from J2 to the skin

Station 0 is the physical tip inserted into J2. The connector mouth faces the EMG shell wall. J2 contacts the lower face of the tail; the skin electrodes are on the opposite face. The model measures along the centre of the flex thickness. Size-specific spacer noses give the same drawn length for M, L and XL. Both bends have a nominal 2.0 mm centreline radius. The lower bend angle depends on the spacer nose position.

| Feature | Nominal station from the tail tip |
|---|---:|
| Start widening from 18.6 mm | 9.40 mm |
| Reach the full 30 mm width | 23.35 mm |
| Pod 1 centre | 26.90 mm |
| Constant-width portion of the proximal notch | 42.40–87.40 mm |
| Pod 16 centre | 169.40 mm |

The flex drawing uses 4.40 mm from the seated tip to the shell wall and 22.50 mm along the flex from the wall to pod 1. The seated depth is an estimate from the connector drawing and installed footprint. The 3.5 mm minimum flat end zone is a separate connector requirement. If the tip seats 4.80 mm deep, 22.10 mm remains outside the wall. The shortest paths are 20.68 mm on M, 21.95 mm on L and 21.87 mm on XL. This leaves 1.42, 0.15 and 0.23 mm respectively before other tolerances. The per-size spacers must accommodate the available length with the installed geometry. The notch stays +15.5 to +60.5 mm from pod 1. [Connector drawing](https://datasheet.lcsc.com/datasheet/pdf/21315e208d3a783ab3f29e766cf5faa3.pdf)

The brief asked for a path round the wrist in both directions from J2. A two-way chain needs a branch at the outer wall, exactly where the tail comes down and where a pod would sit. Unrolled, the outward branch folds back over the tail, so it would have to split into two 5 mm rails that pass either side of the tail. The one-way chain avoids the branch and puts the closure beside the EMG shell's lug. Its cost is wire length. On the 9.5 mm flex on size M, pod 16 is 147 mm from the outer wall along the skin, and the farthest pod of a two-way chain centred on the top of the wrist is 112 mm from it. With the 20 mm from J2 down to the skin, the longest pair is about 166 mm one way and about 132 mm two ways.

### Bend radii

The fab asks for a bend radius of at least 10 times the thickness on a flex with more than one copper layer, which is 2.0 mm for a 0.2 mm flex. The two bends at the outer wall are drawn at 2.0 mm and are made once, at assembly. The tightest link between strap pods bends at 4.2 mm on size M, 4.6 mm on L, 4.8 mm on XL and 2.16 mm on S. Under the shells the flex follows the skin, where the radius is 12 mm or more.

Across M/L/XL, the latest nominal end of the lower bend is at station 19.25 mm on XL. The case allowance adds 0.40 mm for seating, 0.30 mm for the printed nose and peg, and 0.50 mm for the transition onto the skin. Put the nearest copper edge of each via land at station 20.50 mm or beyond. A 0.55 mm round land therefore needs a centre at or beyond 20.775 mm.

### Layers and thickness

`fab_profile` returned the project's rigid-board profile, so the flex limits below were read from the fab's flex capability page on 9 Dec 2026.

| Item | What the fab offers | Proposal |
|---|---|---|
| Copper layers | 1, 2 or 4 | 4 |
| Finished thickness with 4 layers | 0.2 to 0.45 mm | 0.2 mm |
| Copper | 12, 18 or 35 µm | 12 µm |
| Track and gap with 12 µm copper | 0.075 mm (3 mil) | 0.10 mm, as on the rev C flex |
| Vias | 0.3 mm hole in a 0.55 mm pad at the base price | the same, only under pods and under the shells |
| Finish | Standard flex finish listed as ENIG | Hard gold on the skin electrodes per the Rev D requirement. Confirm selective finish and masking with the fab. |
| Outline tolerance | ±0.1 mm, or ±0.05 mm on request | ±0.05 mm at the tail |

Four layers are proposed because 16 channel pairs, the bias line and 15 digital and supply lines have to pass the pods near J2. Between the pad rows there are two lanes 3.5 mm wide, and each holds 17 tracks on one layer. The proposed use of the layers, from the skin outward, is pads and EMG pairs, a ground layer, the sensor bus and the supplies, and a second ground layer. The ground layer between them shields the microvolt EMG wires from the bus clock. Ground copper is left out behind the P and N pads, as on the rev C flex.

J2 accepts a flex 0.20 ± 0.03 mm thick and 18.6 ± 0.05 mm wide, with contacts 0.30 mm wide in two staggered rows, as the [connector drawing](https://datasheet.lcsc.com/datasheet/pdf/21315e208d3a783ab3f29e766cf5faa3.pdf) shows. A 0.2 mm four-layer flex is at that thickness without a stiffener. With the cover film removed over the contacts it is about 0.17 mm, which is the lower limit. The fab has to confirm 0.20 ± 0.03 mm at the contacts before the flex is drawn.

### Stiffeners

- The tail gets no stiffener, because the four-layer flex already has the thickness J2 accepts.
- Each sensor tab (section 4) gets a 0.2 mm stiffener of board material on the face away from the solder pads.
- The pads need no stiffener, because the flex is glued down under the shells and held by the pod body on the strap.

### How the 61 lines are distributed

| Lines | J2 pins | Where they run |
|---|---|---|
| 32 EMG lines | 2 to 37 | Channel n goes to pod n. Each pair runs side by side in the lanes between the pad rows and ends at its pod, so 16 pairs pass pod 1 and one pair reaches pod 16. |
| 6 analog grounds | 1, 10, 19, 29, 38, 39 | Guard tracks between groups of four pairs, joined to the two ground layers. |
| Bias | 20 | One track through all 16 middle pads. |
| Sensor bus, selects and interrupt | 44 to 53 | On the third layer along the distal edge, with no branch until pod 10. Each select line ends at its own pod. |
| Optical module lines | 55 to 57 | The same lane, ending at pod 13. |
| Pod supply and LED supply | 41, 42 | The same layer, 0.3 mm wide or more. The LED supply carries the LED pulses to pod 13. |
| 4 digital grounds | 40, 43, 54, 58 | The second ground layer under the bus. |

## 4. Pod boards

### Which pod carries which sensor

Nine or ten pods in a row are under the module, and the original pin table's sensor pods (1, 2, 7, 9, 11, 14, 16) are never more than four apart. Some of them therefore always fall under a shell where the room is about 1 mm, and the lowest sensor stack needs 2.25 mm. The proposal uses pods 10 to 16. Pod 10 sits under the battery shell’s outer wall on size S.

| Net on J2 | Sensor | Pod before the band concept | Pod in the band concept | Where that is on size M |
|---|---|---|---|---|
| CS_PRESS1 | BMP581 | 2 | 10 | radial side, below the battery shell |
| CS_PRESS2 | BMP581 | 7 | 12 | palm side, toward the thumb |
| CS_PRESS3 | BMP581 | 11 | 14 | palm side, toward the little finger |
| CS_PRESS4 | BMP581 | 14 | 16 | ulnar side, at the free end |
| CS_ACC1 | LIS2DW12 | 1 | 11 | radial side |
| CS_ACC2 | LIS2DW12 | 16 | 15 | palm side, ulnar edge |
| I2C and INT_PPG | MAXM86161 | 9 | 13 | middle of the palm side |

Pod 15 carries the second accelerometer and pod 16 carries the fourth pressure sensor, as agreed on 12 December. This spaces the four pressure sensors two pod pitches apart, 19 mm on M/L/XL and 16.4 mm on S.

Radial means the thumb side of the wrist and ulnar the little-finger side. Those sides assume the EMG shell is worn on the ulnar side, as in the earlier band concept.

### Boards and attachment

The optical board sits in a proximal wing on pod 13. Its five flex lands, in order, carry DGND, VLED, SDA, SCL and the optical interrupt. The electrical drawings agree on all five. The routed tab is 2.45 mm wide and ends at y = +17.50 mm. The 6.2 × 6.4 × 0.4 mm rigid board ends at y = +17.40 mm, so the tab projects 0.10 mm past it. The saved assembly reports no band-body overlaps on M, L or XL. The revised channel leaves 0.35 mm at both sides and the tip of the tab. The model gives 0.05 mm at each edge after the combined 0.30 mm tolerance allowance.

Each of the six SPI pods instead has a seven-land attachment in the flex lane. The pressure board’s mechanical seat depends on the single-pod silicone seal trial.

| Board | Parts | Height needed from the skin | Available in a strap pod |
|---|---|---|---|
| Pressure | BMP581 facing the skin behind a silicone face, two 100 nF capacitors, the interrupt transistor | 2.8 mm, of which 0.4 mm is the pod body over the parts | 4.9 mm. Pod 10 on size S has 3.8 mm under the battery shell. |
| Accelerometer | LIS2DW12, two 100 nF capacitors, the interrupt transistor | 2.25 mm | 4.9 mm |
| Optical | MAXM86161 facing the skin through a window, two 1 µF capacitors on its VLDO and VREF pins, two 10 µF capacitors on VLED | 3.35 mm | 4.9 mm |

The six SPI sensors share the interrupt line INT_POD, which is active low. Each board needs a small transistor between the sensor's interrupt pin and that line, so that a sensor whose pin rests low after reset does not hold the shared line down. The sensor's pin is then set active high in firmware.

### Supply ranges

The pod rail is 1.9 V and can reach 1.995 V.

- The BMP581 runs from 1.65 to 3.6 V on VDD and 1.08 to 3.6 V on VDDIO. [Bosch product page](https://www.bosch-sensortec.com/products/environmental-sensors/pressure-sensors/bmp581/)
- The LIS2DW12 runs from 1.62 to 3.6 V. This figure comes from a search result that quotes ST's page, because the page itself did not load. [ST product page](https://www.st.com/en/mems-and-sensors/lis2dw12.html)
- The MAXM86161 has no 1.8 V supply pin. It runs from VLED at 3.0 to 5.5 V and makes 1.8 V with its own regulator, whose output pin VLDO must not be driven above 2.2 V. Its enable pin LDO_EN has to be pulled high on the pod board and tolerates 6.0 V. [Datasheet](../datasheets/maxm86161.pdf)

The pressure sensors and accelerometers operate within their supply ranges at 1.995 V. Check the optical supply separately at the module during LED pulses near the end of battery discharge.

## 5. The strap

One strap of 20 mm woven elastic, as in rev C. It is fixed to the battery shell's lug, passes through a sleeve in each strap pod, goes through the EMG shell's lug and folds back onto itself with hook-and-loop tape. The pods slide on the strap, and the flex links set their spacing. Opening the fold lets the band open fully, so it does not have to stretch over the hand. The closure sits on the ulnar side of the wrist, where the earlier band concept already put its gap.

## Decisions for the first flex

On 12 December the M/L/XL design was approved with 9.5 mm pitch, a one-way strip from J2, the sensor map in section 4, and all three pad rows shifted 4.5 mm toward the hand. Compare EMG noise at pods 1 and 16 on the first prototype. Size S needs a separate bend trial.

## Before the first hardware build

The populated [size M assembly](../../mech/rev_d_devkit/wrist_module/wrist_module_assembly.step) includes the three shells, size-specific spacers, hinge plate and keeper, routed flex, and accelerometer and optical boards. M, L and XL have passed the nominal CAD overlap check. Size S needs a separate flex.

- [ ] **Try the size M fit print.** Fit the plate and keeper, measure hinge play, then bond a dummy strip with the shells pulled apart and the hinges at the open end of their play. Check that the strip stays slack, the backing supports the pads across the spacer steps, and the closure gives at least 8.0 mm on the wrist. Seat the tail in J2 and check both 2.0 mm bends. Try the pod 13 board hold-down and move the tensioned strap through its full side play. The modeled vertical clearance over the wing is 0.05 mm. [Fit dimensions and bonding sequence](../../mech/rev_d_devkit/wrist_module/band_fit.json) · [Assembly checks](../../mech/rev_d_devkit/wrist_module/assembly_checks.json)
- [ ] **Run the single-pod pressure trial.** Adapt the recorder for the QT Py and BMP581. Save a 60-second open-air trace, then record five presses at the same displacement with the sealed shoe and repeat with the vent open. Use the result to decide the seal before drawing the pressure board and seat. [Protocol](field-guide.html#pod-purchases) · [Existing Bosch-board recorder](../../extra/pressure_bench/README.md)
- [ ] **Confirm the flex construction with the fab.** Record the copper thickness, exposed contact thickness, skin-pad gold finish, tail and tab edge clearances, plugged SPI-land vias and precision outline tolerance. Enter the confirmed four-layer stackup in KiCad and rerun checks before exporting. The board file currently specifies 0.40 mm and the target build is 0.20 mm. [Flex fabrication questions](../../boards/neurband_d_flex/README.md)
- [ ] **Resolve pod-board fabrication.** Confirm the accelerometer stackup, panel assembly for both boards, optical-board assembly at 0.4 mm and optical sensor availability. [Accelerometer board](../../boards/neurband_d_pod_acc/README.md) · [Optical board](../../boards/neurband_d_pod_ppg/README.md)

## Limits of the fit checks

- The wrist model approximates a real wrist. Backing compression, pad preload and strap clearance under tension need a physical fit check.
- The radio range with pads near the antenna is not measured. The range test already listed in devkit_interfaces.md should include a flex dummy.
