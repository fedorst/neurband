# Rev D devkit: interfaces and board outline (draft for review)

Written on 20 Nov 2026. This is the draft for the schematic and the board layout, and nothing in
it has been built. The 3D concept is `mech/rev_d_devkit/devkit16_fit.step` (from `band16.py`).

## How to review this

You do not need to check every line. Check three things:

- that every sensor in the BOM has its wires here;
- that the two choices called out below read sensibly to you;
- that the outline in the 3D view matches what you want the band to look like.

## 1. Flex connector: what crosses from the electrode flex to the main board

The electrode flex plugs into the main board through one 61-contact connector with 0.3 mm pitch,
about 22.5 mm wide (CAX-AFE03-61XMB-1.0H in the fab's stock, 1.0 mm tall). Each pin is one wire.
The order keeps the 32 EMG lines in one block, with ground lines between groups of channels, and
the digital lines in a separate block behind two ground lines. That keeps the fast-switching
digital wires away from the microvolt EMG wires. Each channel's P and N lines sit next to each
other, so any interference reaches both equally and the ADS1298 cancels it when it takes the
difference.

| Pin | Name | What it carries |
|---|---|---|
| 1 | AGND | analog ground, shields the EMG lines from the connector's edge |
| 2 | CH1_P | EMG channel 1, P pad (one side of the bipolar pair) |
| 3 | CH1_N | EMG channel 1, N pad (the other side) |
| 4 | CH2_P | EMG channel 2, P pad (one side of the bipolar pair) |
| 5 | CH2_N | EMG channel 2, N pad (the other side) |
| 6 | CH3_P | EMG channel 3, P pad (one side of the bipolar pair) |
| 7 | CH3_N | EMG channel 3, N pad (the other side) |
| 8 | CH4_P | EMG channel 4, P pad (one side of the bipolar pair) |
| 9 | CH4_N | EMG channel 4, N pad (the other side) |
| 10 | AGND | analog ground between groups of four channels |
| 11 | CH5_P | EMG channel 5, P pad (one side of the bipolar pair) |
| 12 | CH5_N | EMG channel 5, N pad (the other side) |
| 13 | CH6_P | EMG channel 6, P pad (one side of the bipolar pair) |
| 14 | CH6_N | EMG channel 6, N pad (the other side) |
| 15 | CH7_P | EMG channel 7, P pad (one side of the bipolar pair) |
| 16 | CH7_N | EMG channel 7, N pad (the other side) |
| 17 | CH8_P | EMG channel 8, P pad (one side of the bipolar pair) |
| 18 | CH8_N | EMG channel 8, N pad (the other side) |
| 19 | AGND | analog ground between groups of four channels |
| 20 | BIAS | driven bias: the ADS1298s hold the body at mid-supply through all 16 middle pads |
| 21 | CH9_P | EMG channel 9, P pad (one side of the bipolar pair) |
| 22 | CH9_N | EMG channel 9, N pad (the other side) |
| 23 | CH10_P | EMG channel 10, P pad (one side of the bipolar pair) |
| 24 | CH10_N | EMG channel 10, N pad (the other side) |
| 25 | CH11_P | EMG channel 11, P pad (one side of the bipolar pair) |
| 26 | CH11_N | EMG channel 11, N pad (the other side) |
| 27 | CH12_P | EMG channel 12, P pad (one side of the bipolar pair) |
| 28 | CH12_N | EMG channel 12, N pad (the other side) |
| 29 | AGND | analog ground between groups of four channels |
| 30 | CH13_P | EMG channel 13, P pad (one side of the bipolar pair) |
| 31 | CH13_N | EMG channel 13, N pad (the other side) |
| 32 | CH14_P | EMG channel 14, P pad (one side of the bipolar pair) |
| 33 | CH14_N | EMG channel 14, N pad (the other side) |
| 34 | CH15_P | EMG channel 15, P pad (one side of the bipolar pair) |
| 35 | CH15_N | EMG channel 15, N pad (the other side) |
| 36 | CH16_P | EMG channel 16, P pad (one side of the bipolar pair) |
| 37 | CH16_N | EMG channel 16, N pad (the other side) |
| 38 | AGND | analog ground, end of the EMG section |
| 39 | AGND | second ground: a gap between analog and digital lines |
| 40 | DGND | digital ground for the pod sensors |
| 41 | VDD_POD | 1.8 V supply for the pod sensor boards, switched off by the PMIC when unused |
| 42 | VLED | supply for the optical module's LEDs |
| 43 | DGND | digital ground |
| 44 | SPI_SCK | pod sensor bus clock |
| 45 | SPI_MOSI | pod sensor bus data to the sensors |
| 46 | SPI_MISO | pod sensor bus data from the sensors |
| 47 | CS_PRESS1 | select line for the BMP581 pressure sensor in pod 2 |
| 48 | CS_PRESS2 | select line for the BMP581 pressure sensor in pod 7 |
| 49 | CS_PRESS3 | select line for the BMP581 pressure sensor in pod 11 |
| 50 | CS_PRESS4 | select line for the BMP581 pressure sensor in pod 14 |
| 51 | CS_ACC1 | select line for the LIS2DW12 accelerometer in pod 1 |
| 52 | CS_ACC2 | select line for the LIS2DW12 accelerometer in pod 16 |
| 53 | INT_POD | shared interrupt from the pod sensors (open drain): 'new data ready' |
| 54 | DGND | digital ground |
| 55 | I2C_SDA | data line to the optical module (MAXM86161, I2C only) |
| 56 | I2C_SCL | clock line to the optical module |
| 57 | INT_PPG | interrupt from the optical module |
| 58 | DGND | digital ground |
| 59 | NC | spare |
| 60 | NC | spare |
| 61 | NC | spare |


The table uses 32 EMG lines, 1 bias line, 6 analog grounds, 4 digital grounds, 2 supplies, the pod
sensor bus (3 shared wires, 6 select lines and 1 interrupt) and 3 lines for the optical module.
That leaves 3 pins spare.

The first choice to review is the pod sensor bus. The pod sensors share one SPI bus, and each gets its own select line. The alternative is
I2C, which needs only 2 wires, but four identical pressure sensors cannot share one I2C bus,
because each part offers at most two addresses. The ILPS28QSW pressure sensor talks only I2C or
I3C, which is why the BMP581 (SPI or I2C) replaced it. The optical module (MAXM86161) only talks
I2C, so it gets its own two wires.

## 2. The main chip's pins: nRF54LM20B in QFN52 (32 general-purpose pins)

| Group | Pins | What for |
|---|---|---|
| ADS1298 x 2 | 9 | SPI clock, data in, data out (3); one select per chip (2); data ready (1, both chips run on one clock); start, reset and power-down, shared (3) |
| IMU and storage | 6 | second SPI bus: clock, data in, data out (3); select for the IMU and for the SD NAND (2); IMU interrupt (1). The IMU's sampling is paced by the ADS1298 data-ready line wired straight to its INT2 pin, which costs no chip pin |
| Pod sensors | 10 | third SPI bus (3), six select lines (6), shared interrupt (1) |
| Optical module and PMIC | 4 | one I2C bus for both (2); optical interrupt (1); PMIC interrupt (1) |
| Button and LED | 2 | |
| Total | 31 of 32 | |

USB, the debug port (SWD) and the 2.4 GHz antenna use dedicated pins and are not counted.

The second choice to review is the pin budget. 31 of 32 pins leaves one spare. If the schematic needs more, a small 3-to-8 decoder chip
on the main board can turn 3 pins into the 6 pod select lines, which frees 3 pins.

## 3. Board outline and zones

| Item | Value |
|---|---|
| Board | 34.4 mm across the wrist x 31.7 mm along the arm, 1.0 mm thick, corners rounded |
| Module | 37 x 34.3 mm, 9.2 mm above the skin at the top, curved underside carrying the pads of pods 3 to 6 |
| Flex connector | centred on the distal edge (toward the hand), where the flex tail enters between pods 4 and 5 |
| Cell | one 1.5 x 30 x 25 mm pouch cell above the board, pushed to the distal end |
| Antenna zone | the proximal 6.2 mm of the board: the nRF54LM20B's antenna sits here, with no cell, no metal and no copper fill above or below it (red marker in the 3D view) |
| Under the cell | top-side parts no taller than 1.2 mm (the ADS1298s, the main chip, the storage, the IMU) |
| Underside wedge | parts no taller than 0.8 mm on the board's underside wherever the curved floor has dropped far enough, which is everywhere more than 4.4 mm from the centre line: two strips about 12 mm wide. This is where most resistors and capacitors go |
| Charge and USB clip | four pads on the underside at the proximal end, outside the antenna zone (power, ground, USB D+ and D-). A printed clip with four spring pins snaps onto the module's proximal end, which it can only do with the band off the wrist |

## 4. Power and runtime (estimates)

| Use | Power | Runtime on one 1.5 mm cell (about 100 mAh) |
|---|---|---|
| Everything recording at full rate | 22 to 25 mW | about 12 to 14 h |
| The same, plus streaming EMG to the PC for the full model | 25 to 30 mW | about 10 to 12 h |
| EMG and IMU only, decoding on the band | about 15 mW | about 20 h |

## Open points

- The exact cell: a 1.5 mm cell of about 30 x 25 mm, chosen from what can be bought.
- How the pod sensor boards attach: small rigid boards, assembled with the main board order and
  soldered onto pads on the flex by their edge pads.
- The BMP581's sealing against the skin through the pod's silicone face.
- The second ADS1298's daisy-chain or separate-select wiring is settled in the schematic.
