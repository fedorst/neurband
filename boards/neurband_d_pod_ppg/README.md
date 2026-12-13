# Rev D pod optical board (MAXM86161)

This board carries the MAXM86161 optical heart-rate module for pod 13 of the rev D electrode flex. The module looks at the skin through a pocket in a wing beside the pod, and the board is soldered to a five-land tab of the flex. It is not to be ordered yet.

## Files

| File | What it is |
|---|---|
| `neurband_d_pod_ppg.kicad_sch`, `.kicad_pcb`, `.kicad_pro` | The KiCad project |
| `plan.json`, `expect.net` | The schematic plan and the expected netlist that `kicad_edit plan_apply` draws from |
| `gen_pod_ppg_lib.py` | Generator for the project library (MAXM86161 symbol and footprint, tab symbol and footprint). It uses `../neurband_d_pod_acc/pod_lib.py`. |
| `layout_ops.py` | The outline, placement, hand routing and pours as `kicad_edit` operations |
| `fit_proposal.json` | The seat geometry agreed with the case and flex threads, in the module frame |
| `neurband_d_pod_ppg.fab.json` | Fabrication options and measured features, marked `"order": false` |

The pad check for this board is in `../neurband_d_pod_acc/check_mirror.py`.

## The seat

The lane between the pad rows is 3.5 mm wide and carries the bus, so the module cannot look through the flex there. The case thread (wrist module, t1796835111-223) and the flex thread (electrode band, t1796856691-253) agreed this seat with the pod sensor board thread (t1797113879-67) on 12 and 13 December 2026. All positions use the module frame from `boards/neurband_d_flex/flex_d_params.py`: d along the strip from pod 13's centre, Y along the arm toward the elbow, and z outward from the skin.

| Item | Position |
|---|---|
| Wing on pod 13's body (case) | d -4.5 to +5.45, Y +10.5 to +18.85, 3.15 mm tall, outside the 20 mm webbing |
| Board | d -3.1 to +3.1, Y 11.0 to 17.40, z 1.45 to 1.85 (0.4 mm thick), in a board space 0.40 mm larger all round, held by silicone or an adhesive dot |
| Module | Centre d -0.80, Y +14.60, long side along Y, face at the skin (z 0 to -0.10) |
| Photodiode window on the module face | 2.03 x 1.74 mm, centred at d -0.80, Y 15.44 |
| LED window on the module face | 2.01 x 0.80 mm, centred at d -0.80, Y 13.30 |
| Pocket through the wing face | 3.3 x 4.7 mm, d -2.45 to +0.85, Y 12.25 to 16.95, open, module flush, black silicone in the 0.20 mm gap |
| Flex tab | d +1.65 to +4.10 from Y +10.5 to +17.50, five lands on its outer face at d +2.40 |
| Tab rise | S-bend at radius 2.0 mm from the skin plane to z 1.07, between Y 10.5 and 13.4, one copper layer, no vias |
| Tab under the lands | 0.33 mm thick (0.20 flex, 0.10 polyimide stiffener, about 0.03 adhesive), provisional |
| Wing floor | z 0.55 under d -3.2 to +1.30, Y 10.9 to 12.35 (the 10 uF capacitors), z 0.85 under the rest of the board, z 1.07 under the flat tab from Y 13.4 |

The window positions come from ADI package outline 21-100309 rev B. The drawing does not name the two windows. This README calls the small one the LED window because the LED driver pins 6 to 8 are at that end of the package. Both windows lie inside the pocket with at least 0.64 mm to spare (case model commit 0c46884).

The board ends at Y 17.40 so that the copper of tab pad 5 stays 0.2 mm from the edge. The case thread confirmed that board space on 13 December 2026. Its fitted assembly is `mech/rev_d_devkit/wrist_module/wrist_module_assembly.step` (commit 62c492d), and `band_fit.json` holds the populated fit under `pod13_wing` and `populated_pods`. No part of the board overlaps the wing on M, L or XL. The pocket is 0.20 mm wider than the module on each side because a 0.10 mm gap went negative at full print tolerance. The silicone in that gap is the optical seal.

## Pin mapping

The board is drawn seen from the skin: its F side carries the module, the capacitors and the tab pads, and faces the skin. KiCad x = 103.1 + d and y = 89.0 + Y. This is the same view and the same axes as the flex file, so a pad here sits at the same x and y as the flex land it meets, with no mirror.

| Pad (and flex tab land) | Net | Y | Connects to |
|---|---|---|---|
| 1 | DGND | 13.70 | Module pins 9 (PGND), 10 (GND_DIG) and 11 (GND_ANA), all capacitors |
| 2 | VLED | 14.50 | Module pins 5 (VLED) and 3 (LDO_EN), C1, C2 |
| 3 | I2C_SDA | 15.30 | Module pin 1 (SDA) |
| 4 | I2C_SCL | 16.10 | Module pin 2 (SCL) |
| 5 | INT_PPG | 16.90 | Module pin 14 (INTB) |

The flex thread chose the order of lands 3 to 5 so that its single-layer tab needs no crossing. `check_mirror.py` compares every pad's position and net with `fit_proposal.json` and with the routed flex board's footprint `neurband_d_flex:SensorTab_PPG_1x05_P0.8`. On 13 December 2026 it printed `ok` for all five pads: the lands sit at d +2.40, Y 13.70 to 16.90 with the same nets.

## Circuit

- The MAXM86161 has no 1.8 V supply pin. It runs from VLED (3.0 V to 5.5 V, datasheet page 7) and makes its own 1.8 V with an internal regulator. VDD_POD is not used on this board.
- LDO_EN is tied to VLED. Its absolute maximum is 6.0 V (page 7), and it reads high from 1.1 V (page 10). The module therefore starts whenever VLED is on.
- C3 (1 uF) decouples VLDO and C4 (1 uF) decouples VREF, each to ground, as the pin table on page 14 and the layout notes on page 30 ask.
- C1 and C2 are two 10 uF, 10 V X5R capacitors at VLED. The pin table asks for 10 uF. Two parts are used because a 0402 X5R part keeps only part of its capacitance at 5 V. About 8 uF remaining at 5 V is an estimate, to be read from the maker's DC-bias curve. Samsung gives their height as 0.50 +/- 0.20 mm, so they hang down to z 0.75 at most. They sit at d -2.1 to +1.3, Y 11.3 to 12.0, 0.25 mm clear of the tab channel where the tab is still rising, and the case model has a floor at z 0.55 under them, which leaves 0.20 mm nominal and 0.05 mm at full tolerance.
- INTB is an open-drain output (pin table page 14, VOL_OD on page 10). Its pull-up and the I2C pull-ups are on the centre board.
- SDA, SCL and INTB are rated to 6.0 V with respect to ground whatever VLED is (page 7). The board therefore does not load the PMIC's I2C bus while VLED is off.
- Pins 6 to 8 are LED driver nodes. They are soldered to isolated pads and connect to nothing (page 14). GPIO (pin 13) is not used.
- The MAXM86161 footprint follows ADI land pattern 90-100106 rev A: 0.66 x 0.40 mm pads, rows 1.90 mm apart, 0.60 mm pitch. The devkit library's `Devkit:LGA-14_L3.0-W2.5-P0.50-BR` is a 3.0 x 2.5 mm LGA at 0.5 mm pitch with pads on four sides, so it does not fit this module. Both ADI drawings are saved in `docs/datasheets/` (`maxm86161_outline_21-100309.pdf`, `maxm86161_land_90-100106.pdf`), kept locally and not tracked in git, because the repo ignores PDFs.

## Board

The board is 6.2 x 6.4 mm, 0.4 mm thick, with two copper layers. F.Cu (skin side) carries the parts, the tab pads and most routing, plus a DGND pour. B.Cu (top side) carries four short crossings and a DGND pour. Four nets change layer through vias in the 1 mm strip between the module and the tab: SDA, LDO_EN to VLED, VLDO to its capacitor on the far side, and the VLED feed. INT_PPG runs round the proximal end on F.Cu. Black solder mask keeps stray light down round the module.

## VLED headroom (system guidance)

The flex thread computed the VLED loop from the routed tracks on 13 December 2026. With 12 um copper it is about 1.45 ohm (0.91 ohm VLED, 0.44 ohm ground, 0.09 ohm in the tail, 0.01 ohm in the pour). With 18 um copper it is about 0.97 ohm. These are estimates until the fab states its copper and the flex is measured.

The module needs at least 3.0 V at its VLED pin. VLED is VSYS through load switch LSOUT2, the centre board, the joint cable to the side board, the side board and J2. The worst voltage at the module during an LED pulse is therefore:

V_module = V_SYS measured - measurement error - I_pulse x (R_path + R_loop)

Here I_pulse is the LED range in use plus a few mA for the module itself. R_loop is the 1.45 ohm of the flex above. R_path is everything before J2: the load switch resistance from the PMIC data sheet, the centre and side board tracks, the joint cable and the connector contacts, in both the supply and the ground return. The supply specification allows VSYS down to 3.0 V, and at that floor even the 31 mA default range has no guaranteed margin.

Firmware should apply three thresholds, each including a margin of about 0.1 V for rail and measurement tolerance:

1. Turn optical sampling off, or mark its data invalid, when the measured VSYS under load is below T_off = 3.0 V + measurement error + 0.035 A x (R_path + R_loop) + margin. With R_path = 0, 1 % measurement error and 1.45 ohm, T_off is about 3.18 V.
2. Use only the 31 mA range between T_off and T_124.
3. Allow the 124 mA range only above T_124 = 3.0 V + measurement error + 0.13 A x (R_path + R_loop) + margin. With the same assumptions T_124 is about 3.32 V.

These figures come from the routed estimate. Physical validation has to measure VLED at the module pin during a pulse, with C1 and C2 fitted, at VSYS between 3.0 V and 3.4 V. The thresholds are then set from that measurement.

## Parts

Stock is in the fab's stock as read on 12 December 2026.

| Ref | Part | MPN | Package | Stock |
|---|---|---|---|---|
| U1 | Optical module, Analog Devices | MAXM86161EFD+T | OLGA-14 2.9 x 4.3 x 1.4 mm | 1 |
| C1, C2 | 10 uF 10 V X5R, Samsung | CL05A106MP5NUNC | 0402 | 1,359,398 |
| C3, C4 | 1 uF 6.3 V X5R, Murata | GRM033R60J105MEA2D | 0201 | 5,046,295 |
| J1 | The five tab pads, not assembled | none | | |

The 10 V capacitor is an extended part because the basic 10 uF 0402 is rated 6.3 V, too close to VLED's 5.5 V maximum.

## Checks

- The schematic was drawn from `plan.json`. `kicad_edit audit` reports 0 findings, KiCad's ERC reports 0 errors and 0 warnings, and the netlist matches `expect.net` (7 nets, 23 pins).
- `kicad-cli pcb drc --schematic-parity --severity-all` reports 0 violations, 0 unconnected items and 0 parity items.
- The board rules follow the fab's base-price limits: 0.1 mm tracks and gaps, 0.45 mm vias with a 0.2 mm drill, 0.2 mm copper to edge.

## Open points

1. The fab's stock has 1 MAXM86161EFD+T. A build needs another source or parts supplied to the fab.
2. The MAXM86161 and the 0201 parts need the fab's standard assembly, which takes boards from 70 x 70 mm with rails and fiducials, so the board needs a panel. The fab also has to confirm assembly on a 0.4 mm board. The fallback is 0.6 mm, which puts the board top at z 2.05.
3. The seat exists only as a candidate in the case model (`mech/rev_d_devkit/wrist_module/band_cad.py`, parameters `WING_*`). The pod design still has to take the wing, the pocket with 0.3 mm corner radii, the tab channel, the 0.8 mm floor strip between pocket and channel, and the sealing.
4. The case model at commit 61fe2f6 keeps every clearance positive at the fab's +/-0.2 mm outline, +/-0.1 mm thickness and +/-0.15 mm print tolerance, with 0.05 mm left at worst. The board does not touch the lid, so silicone or an adhesive dot holds it.
5. The flex's tab thickness (0.33 mm) and its copper (12 or 18 um) wait for the fab.
6. The module has no 3D model in the project, so the 3D render shows its pads only.
7. Crosstalk and contact through the open pocket with silicone round the module need a bench test. No cover glass is planned.
8. Each `plan_apply` redraws the schematic and resets J1's "exclude from BOM" and "exclude from position files" flags. After a redraw, set them again with `kicad_edit`, and re-import with fresh footprints.
