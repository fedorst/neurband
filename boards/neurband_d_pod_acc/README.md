# Rev D pod accelerometer board (LIS2DW12)

This board carries one LIS2DW12 accelerometer for pods 11 and 15 of the rev D electrode flex. It is soldered face down onto the row of seven lands on the flex's outer face (the face away from the skin). It is not to be ordered yet.

## Files

| File | What it is |
|---|---|
| `neurband_d_pod_acc.kicad_sch`, `.kicad_pcb`, `.kicad_pro` | The KiCad project |
| `plan.json`, `expect.net` | The schematic plan and the expected netlist that `kicad_edit plan_apply` draws from |
| `gen_pod_acc_lib.py`, `pod_lib.py` | Generators for the project library (LIS2DW12 symbol, land symbol, land footprint) |
| `layout_ops.py`, `outline_ops.py` | The placement, hand routing and outline as `kicad_edit` operations |
| `check_mirror.py` | Checks that every pad of both pod boards meets its flex land with the same net, against the footprints and the routed flex board |
| `neurband_d_pod_acc.fab.json` | Fabrication options and measured features, marked `"order": false` |

## Board

The board is 7.0 x 3.3 mm and 0.8 mm thick, with four copper layers. All parts are on the top side. The seven land pads are on the bottom.

| Layer | Use |
|---|---|
| F.Cu | Parts, supply and interrupt routing |
| In1.Cu | Solid DGND plane |
| In2.Cu | SPI_MISO and SPI_MOSI, which cross under the land row, and VDD_POD from land 7 to the decoupler |
| B.Cu | The seven land pads, short stubs from the vias, and a DGND pour |

Two layers were tried first. The lands fill the middle 0.9 mm of the 3.3 mm board, so every via has to sit in a strip above or below the land row, and the tracks from the vias to lands 2 to 5 had to cross, so In2 carries the two crossing lines. In1 gives the sensor a ground plane under its whole outline.

The top of the LIS2DW12 sits about 1.75 mm above the skin: 0.20 mm flex, about 0.05 mm solder, 0.8 mm board and the 0.7 mm package (ST DS11811 Figure 18). The pod stack allows 2.25 mm.

## Pin mapping

| Pad (and flex land) | Net | Connects to |
|---|---|---|
| 1 | DGND | U1 pins 6, 7 (RES) and 8, C1, C3, Q1 source, R1 |
| 2 | CS | U1 pin 2 (CS) |
| 3 | SPI_SCK | U1 pin 1 (SCL/SPC) |
| 4 | SPI_MOSI | U1 pin 4 (SDA/SDI/SDO) |
| 5 | SPI_MISO | U1 pin 3 (SDO/SA0) |
| 6 | INT_POD | Q1 drain |
| 7 | VDD_POD | U1 pins 9 (VDD) and 10 (VDD_IO), C1, C3 |

Pad 2 carries this pod's own select line. On the flex that is CS_ACC1 at pod 11 and CS_ACC2 at pod 15.

## Mirror check

The flex file is drawn seen from the skin. Its land footprint `neurband_d_flex:SensorLand_1x07_P0.8` has its pads on B.Cu at x = (n - 4) x 0.8 mm, with land 1 at x = -2.4 toward the J2 tail. This board is drawn seen from above, from outside the arm. Its footprint `PodLand_1x07_P0.8_Bottom` has its pads on B.Cu at the same x, with pad 1 at x = -2.4.

Seen from above, the flex's outer face is the mirror image of its KiCad view. To match it, the board is turned 180 degrees in that view, so a board point (x, y) lies over flex point (x, -y). Pad n therefore sits on land n, and the top edge of the board in its KiCad view points toward the elbow.

```
Flex KiCad view (from the skin)          This board's KiCad view (from above)
tail (J2) <- x ->                         tail (J2) <- x ->
  [1][2][3][4][5][6][7]   y = 0              [1][2][3][4][5][6][7]   y = 0
         elbow (+Y) is down                         elbow (+Y) is up
```

`python3 boards/neurband_d_pod_acc/check_mirror.py` prints each pad, its board position, its flex position and the land and net it meets. It also reads the routed flex board and checks the nets of lands TB11 and TB15. The run on 13 December 2026 printed `ok` for all seven pads and for both land rows.

## Circuit

The ST data sheet cited here is DS11811 Rev 9 (September 2024). It is kept locally and not tracked in git, because the repo ignores PDFs.

The LIS2DW12 runs from VDD_POD, which is 1.9 V nominal and at most 1.995 V. Its supply range is 1.62 V to 3.6 V (DS11811 page 1). VDD and VDD_IO are tied together. C1 (100 nF) and C3 (10 uF) sit at VDD, as in DS11811 Figure 6 on page 19. C3 is ceramic where ST shows aluminium.

The sensor's INT1 is push-pull and rests low after reset (DS11811 Table 12, page 20). Q1, a Nexperia PMZB290UNE2 N-channel MOSFET, turns that into an open-drain pull-down on the shared INT_POD line. Its gate is on INT1, its drain on INT_POD and its source on DGND. R1 (100 kohm) holds the gate low while VDD_POD is off and INT1 floats. Q1's gate threshold is at most 0.95 V and its on-resistance is at most 0.68 ohm at 1.8 V gate drive (PMZB290UNE2 data sheet, static characteristics). INT_POD's pull-up stays on the centre board.

Firmware must keep INT1 push-pull and active high (CTRL3 PP_OD = 0 and H_LACTIVE = 0, which are the reset values). Q1 then pulls INT_POD low while the sensor holds INT1 high. The sensor's INT2 pin is left unconnected.

### Back-powering

DS11811 Table 9 on page 12 limits every control input (CS, SCL/SPC, SDA/SDI/SDO and SDO/SA0) to -0.3 V to VDD_IO + 0.3 V. With VDD_POD off, VDD_IO is 0 V, so a line held at 1.9 V would drive current into the sensor and onto the pod rail. The board has no series resistors, because they would limit the current but still leave the pin above 0.3 V. The rule is enforced by the system instead.

- The chip selects fall with the rail, because the centre-board decoder U8 and the select pull-ups run from VDD_POD (docs/rev_d/devkit_interfaces.md, section on U8).
- Firmware drives SPI_SCK and SPI_MOSI low, or sets those pins to inputs with no pull-up, before it switches VDD_POD off. It keeps them that way until VDD_POD is on again.
- SPI_MISO is the sensor's SDO/SA0 pin, which Table 9 also lists. The MCU keeps no pull-up on SPI_MISO while VDD_POD is off.

## Parts

Stock is in the fab's stock as read on 12 December 2026.

| Ref | Part | MPN | Package | Stock |
|---|---|---|---|---|
| U1 | Accelerometer, STMicroelectronics | LIS2DW12TR | LGA-12 2 x 2 x 0.7 mm | 20,587 |
| Q1 | N-channel MOSFET, Nexperia | PMZB290UNE2YL | DFN1006B-3 | 28,697 |
| C1 | 100 nF 10 V X5R, Murata | GRM033R61A104KE15D | 0201 | 2,193,660 |
| C3 | 10 uF 6.3 V X5R, Samsung (a basic part) | CL05A106MQ5NUNC | 0402 | 7,172,600 |
| R1 | 100 kohm 1 %, YAGEO | RC0201FR-07100KL | 0201 | 1,243,792 |
| J1 | The seven land pads, not assembled | none | | |

The 100 nF capacitor and the resistor are 0201 because 0402 parts do not fit beside the LGA in 3.3 mm. The LIS2DW12 already needs the fab's standard assembly, which places 0201.

## Checks

- The schematic was drawn from `plan.json`. `kicad_edit audit` reports 0 findings, KiCad's ERC reports 0 errors and 0 warnings, and the netlist matches `expect.net` (8 nets, 26 pins).
- `kicad-cli pcb drc --schematic-parity --severity-all` reports 0 violations, 0 unconnected items and 0 parity items.
- The board rules follow the fab's base-price limits: 0.1 mm tracks and gaps, 0.45 mm vias with a 0.2 mm drill, 0.2 mm copper to edge.

## Open points

1. The KiCad stackup table still lists two copper layers. The layer count is four, but this KiCad build has no command to rewrite the stackup over its interface. Set the fab's 0.8 mm four-layer stackup in Board Setup before export.
2. The LIS2DW12 and the 0201 parts need the fab's standard assembly, which takes boards from 70 x 70 mm with rails and fiducials. The board needs a panel (KiKit) before ordering.
3. The flex has through vias inside lands 3 (SPI_SCK) and 4 (SPI_MOSI), as the flex thread routed them. Solder will flow into them. The flex thread is asking the fab whether it can plug them. Until then, plan for extra paste or hand soldering at those two lands.
4. Each `plan_apply` redraws the schematic and resets J1's "exclude from BOM" and "exclude from position files" flags. After a redraw, set them again with `kicad_edit` (`{"set": ["J1"], "raw": {"attributes": {...}}}`) and re-import with fresh footprints, because new symbol IDs make `import_netlist` add duplicate footprints.
5. The case model (`mech/rev_d_devkit/wrist_module/wrist_module_assembly.step`, commit 62c492d) fits the board in pods 11 and 15 with its top 1.45 mm under the strap sleeve floor and 0.10 mm to the pad rows on each side. Round the wrist the board is 7.0 mm against the pod's 7.3 mm stiff width, so one end has no wall. A 1.0 mm wall there would cut the free link to the next pod from 2.2 to 1.2 mm, and the tightest strap link on size M would then bend at 2.02 mm against the flex's 2.0 mm limit. The pod design has to cover that open end, or the board has to shrink along the row.
6. Firmware must follow the INT1 and back-powering rules above.
