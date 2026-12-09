# Rev D sensor devkit: bill of materials (draft)

Written on 20 Nov 2026. The devkit carries every sensor that might earn a place in the product,
so that recordings can show which ones help the gesture decoder. The devkit uses the nRF54LM20B inside a Fanstel BM20BC radio module. The production chip decision waits on the full-data run in `experiments/meta_gestures` (see the decision rule in its
RESULTS.md). Stock and prices are from the fab's stock on 19 to 20 Nov 2026, for one unit. Power
figures are engineering estimates from datasheets and have not been measured.

The 3D concept is `mech/rev_d_devkit/devkit16_fit.step` (built by `band16.py`): 16 pods 7.0 mm wide at
the size M pitch of 9.5 mm, and a compact module (37 x 34.3 mm, 9.2 mm above the skin) whose curved
underside carries the pads of the four pods under it. The board parts in it are placeholder blocks.

## Sensors and the chips around them

| Block | Part | MPN | Qty | In the fab's stock | Unit price | Why | Power (estimate) |
|---|---|---|---|---|---|---|---|
| Radio module U1 | Fanstel BM20BC, 10.0 x 16.2 x 2.0 mm, 90 LGA pads: nRF54LM20B with both crystals, the DC/DC inductor, the RF match and a chip antenna inside | BM20BC | 1 | listed as part C55288626 with 0 in stock at $31.49 on 9 Dec 2026, so the fab may be able to source it on request. The default is to buy it from Fanstel or a distributor and supply it to the fab | $8.00 | devkit decoder, recorder, radio and USB interface. It replaced the bare nRF54LM20B-QGAA on 9 Dec 2026, because the 0.4 mm pitch chip could not be routed on this board | 1 to 3 mW for a small model |
| EMG front end | ADS1298 in the 64-ball NFBGA (8 x 8 mm, 0.8 mm ball pitch), on the side board | ADS1298CZXGR | 2 | yes, 2,208 | $22.33 | 16 channels. Lead-off detection gives contact quality per channel. The BGA replaced the 10 x 10 mm TQFP (ADS1298IPAGR) on 29 Nov 2026 so that the side board can be 20 mm wide. This grade is rated 0 to 70 °C | 12 mW for both |
| EMG clock | 2.048 MHz CMOS oscillator, 3.2 x 2.5 mm | OT2EL89CJI-111YLC-2.048M | 1 | yes, 12,966 | $0.48 | one clock for both ADS1298s. The MCU can divide data-ready for IMU sync | family maximum 7.2 mW at 1.8 V and 15 pF, measure actual load |
| IMU | LSM6DSV16X | LSM6DSV16XTR | 1 | yes, 20,119 | $2.86 | arm motion and posture, tap vibration up to 7.68 kHz, ODR-triggered mode for time alignment, and the Qvar input | 0.6 mW (accelerometer, high-performance) to 2 mW (with gyroscope) |
| Pod chip-select decoder U8 | 3-to-8 active-low decoder, TVSOP-16 | SN74LVC138ADGVR (C2867218) | 1 | 172 on 3 Dec 2026 | $0.454 | selects six pods from four MCU outputs | |
| Decoder input pulldowns R318–R321 | 47 kΩ, 0402 | RC0402FR-0747KL (C93943) | 4 | in stock | $0.0028 each | holds the enable and address low at reset | |
| Decoder bypass C306 | 100 nF, 0402 | CL05B104KO5NNNC (C1525) | 1 | in stock | $0.0021 | decouples the switched pod rail at U8 | |
| Pod pressure | barometric pressure sensor, 2 x 2 mm, SPI or I2C | BMP581 | 4 | yes, 9,111 | $2.32 | strap pressure and tendon movement. It shares the pod sensor SPI bus, and its silicone sealing against the skin needs its own design | about 0.1 mW for all four |
| Pod pressure, option | water-resistant pressure sensor, 2.8 x 2.8 mm, I2C or I3C only | ILPS28QSWTR | 4 | yes, 1,083 | $10.86 | a sealable port, but four of them cannot share one I2C bus, so it needs extra wiring | about 0.1 mW for all four |
| Pod accelerometer | 3-axis accelerometer, 2 x 2 mm | LIS2DW12TR | 2 | yes, 1,389 | $0.90 | tap vibration at the skin, to compare with the IMU in the module | about 0.3 mW each at high rate |
| Optical (PPG) | integrated module with LEDs, photodiode and front end, 2.9 x 4.3 mm | MAXM86161EFD+T | 1 | yes, 57 (low) | $21.88 | optical trace of tendon and blood movement. Behind a window in the module floor | 0.3 to 4 mW depending on rate |
| Optical, option | PPG front end only (LEDs and photodiodes separate) | MAX86141ENP+T | 1 | yes, 111 | $5.90 | if the module runs out or a custom optical layout is wanted | as above |
| Qvar pads | two plated pads on the module lid | no part | 2 | | | touch, tap and swipe with the other hand, read by the IMU's Qvar input | about 0 |

## Recording, power and connections

| Block | Part | MPN | Qty | In the fab's stock | Unit price | Why |
|---|---|---|---|---|---|---|
| Storage | SD NAND: an SD card as a soldered 6 x 8 mm chip, 4 Gbit (512 MB) | MKDV4GCL-ABF | 1 | yes, 4,125 | $12.29 | records all sensors at full rate, about 40 min raw or about 1.5 h with lossless compression. Offload over USB with the band off the wrist. It replaced the microSD socket to keep the module compact |
| Storage SPI translator | three signals to storage, one back to MCU | TXU0304RUTR | 1 | listed | $1.14 | connects the 1.8 V bus to 3.0 V storage |
| Module supply ferrite FB2 | ferrite bead, 120 Ω at 100 MHz, 2 A, 50 mΩ, 0603 | BLM18PG121SN1D (C14709, basic) | 1 | yes, 1,312,683 on 9 Dec 2026 | $0.015 | in series between the 1.8 V rail and the module's supply pads, as Fanstel's supply note asks for a switching supply |
| Module supply damping resistor R3 | 0.33 Ω, 1 %, 0402 | RL0402FR-070R33L (C852188, extended. The fab has no basic or preferred 0.33 Ω 0402) | 1 | yes, 9,752 on 9 Dec 2026 | $0.010 | in series with FB2. It removes a 5.6 dB resonance of FB2 with C13, C1 and C2 near 41 kHz that the simulation in sim/rev_d/module_supply.cir shows, and it drops 4.3 mV at 13 mA |
| Module supply capacitor C13 | 47 µF, 6.3 V, X5R, 0805, 1.25 mm tall | CL21A476MQYNNNE (C16780, basic) | 1 | yes, 1,109,012 on 9 Dec 2026 | $0.038 | the 47 µF at the module from the same note, beside C1 (10 µF) and C2 (100 nF) |
| Wake button SW1 | tactile switch, 5.1 x 5.1 mm, 1.5 mm tall, 160 gf | TS-1187A-B-A-B (C318884, basic) | 1 | yes, 387,753 on 9 Dec 2026 | $0.020 | wakes the PMIC on SHPHLD. It replaced the 2.5 mm tall PTS810, which is above the 2.0 mm top height limit |
| USB protection | two-channel ESD clamp | TPD2EUSB30ADRTR | 1 | price pending | | at the clip data contacts |
| Charge input protection | single-line TVS, DFN1006-2L (D2) | H7VL10B | 1 | yes, 705,993 (preferred) | $0.02 | on VBUSIN at clip pad TP1. A spring-pin clip bounces as it seats, and the cable inductance with C101 can ring above 5 V. D2 clamps at 16.7 V, under the nPM1300 VBUS absolute maximum of 22 V. Its 7 V standoff sits above the 5.5 V overvoltage threshold, so it does not conduct at normal USB voltage |
| Storage, larger option | microSD socket, 11.4 x 12.0 x 1.42 mm, plus a 32 GB card | Molex 104031-0811 | 1 | yes, 45,684 | $0.68 | about 45 h at full rate, but the socket does not fit the compact module |
| PMIC | charger, two bucks, load switches, fuel gauge | nPM1300-QEAA-R7 (5 × 5 mm QFN32, the fab’s part C7501206) | 1 | 43 quoted on 3 Dec 2026 | $3.57 | Charges the cell from the clip, supplies the boards and switches the pod sensors off. |
| Charge and USB clip | printed clip with 4 spring pins on power, ground, USB D+ and D-, onto pads under the module's proximal end | P50 spring pins, as rev C | 4 | bought | | charges and copies recordings off over USB in one step. It fits only with the band off the wrist. It replaced NFC charging for the devkit |
| Cell | protected Li-polymer, 80 mAh | DNK 251522 | 1 | supplier sample and stock unconfirmed | | 25 × 15 × 2.5 mm design envelope. It sits on its own wing in the case, on the side of the wrist opposite the side board, and its three wires (ground, thermistor, battery positive) are soldered to J1 on the centre board's right edge. Confirm the protected head, leads and thermistor on a sample |
| Flex connector (J2, side board) | 61-contact FPC, 0.3 mm pitch, 1.0 mm tall | CAX-AFE03-61XMB-1.0H | 1 | yes, 4,644 | $0.31 | 32 EMG lines, bias, 10 grounds, the pod sensor bus and power, 3 spare. The pin list is in devkit_interfaces.md |
| EMG input resistors (RN201 to RN208, side board) | 10 kΩ ×4 isolated array, 0402×4 convex, ±5% | 4D02WGJ0103TCE (the fab's part C25725, preferred) | 8 | yes, 77,759 | $0.006 | one 10 kΩ resistor in series with each of the 32 electrode lines, two channels per array (P and N of each). They replaced 32 discrete 0402 resistors so the lines from J2 to the ADC balls fit the side board. The electrode impedance dominates any P/N mismatch from the 5% tolerance |
| Joint connectors (J3 centre, J4 side) | 32-contact FPC, 0.5 mm pitch, 1.0 mm tall, contacts on both faces | HC-FPC-05-09-32RLTAG | 2 | yes, 3,996 (extended, because the fab has no basic or preferred 0.5 mm FPC connector) | $0.21 | joins the centre board and the EMG side board: the ADC bus and supplies, the pod sensor bus, the optical module lines and the pod rails, with 7 grounds. The pin table is in devkit_interfaces.md |
| Joint cable | flat cable, 32 ways, 0.5 mm pitch, 0.3 mm thick, contacts on the same face at both ends | generic, length to be set | 1 | not in the fab's stock: bought separately | | set the cable length from the 20 mm side board and its fold at the hinge |

## Parts removed with the bare chip

The module contains what these 18 parts did, so they left the centre board on 9 Dec 2026.

| Parts | What they were |
|---|---|
| X1, X2 | 32 MHz and 32.768 kHz crystals |
| L1, L2, L3, C8, C9, C10 | RF matching network |
| AE1 | printed antenna |
| L4 | DC/DC inductor of the chip |
| FB1 | ferrite on the chip's supply |
| C3, C4, C5, C6, C7, C11 | decoupling at the chip's supply and regulator pins |
| R2 | USB tuning resistor |

## Cost and power

The earlier major-parts subtotal was about $92 with the BMP581 and MAXM86161. The storage translator adds $1.14 and the radio module adds $8.00. That subtotal excludes the USB clamp, passives, cell, boards and flex. The two ADS1298s account for about $40 and the optical module for $22.

At 22–25 mW the 80 mAh candidate gives an estimated 10.1–11.4 h of recording. See the [electrical and mechanical assumptions](devkit_interfaces.md).

## Open points

- The production chip, after the full-data run.
- The 16-pod flex layout, the pod attachment and mating tail for the 61-contact connector.
- How the BMP581 is sealed against the skin through the pod's silicone face.
- The MAXM86161's low stock (57): order it early or design for the MAX86141.
- The pod sensor bus runs on the flex next to the EMG lines, which likely needs a 4-layer flex.
