# Rev D sensor devkit: bill of materials (draft)

Written on 20 Nov 2026. The devkit carries every sensor that might earn a place in the product,
so that recordings can show which ones help the gesture decoder. The main chip is not chosen:
it waits on the full-data run in `experiments/meta_gestures` (see the decision rule in its
RESULTS.md). Stock and prices are from the fab's stock on 19 to 20 Nov 2026, for one unit. Power
figures are engineering estimates from datasheets and have not been measured.

The 3D concept is `mech/rev_d_devkit/devkit16_fit.step` (built by `band16.py`): 16 pods 7.0 mm wide at
the size M pitch of 9.5 mm, and a compact module (37 x 34.3 mm, about 11 mm above the skin) whose curved
underside carries the pads of the four pods under it. The board parts in it are placeholder blocks.

## Sensors and the chips around them

| Block | Part | MPN | Qty | In the fab's stock | Unit price | Why | Power (estimate) |
|---|---|---|---|---|---|---|---|
| Main chip | pending | nRF54L15, nRF54LM20B, or a Cortex-M55 with an Ethos-U NPU | 1 | | | runs the decoder. The full-data run decides how big it must be | 1 to 3 mW for a small model |
| EMG front end | ADS1298 | ADS1298IPAGR | 2 | yes, 2,868 | $19.77 | 16 channels. Lead-off detection gives contact quality per channel | 12 mW for both |
| EMG clock | 2.048 MHz CMOS oscillator, 3.2 x 2.5 mm | OT2EL89CJI-111YLC-2.048M | 1 | yes, 12,966 | $0.48 | one clock for both ADS1298s. Their data-ready tick paces the IMU too | about 1 mW, check datasheet |
| IMU | LSM6DSV16X | LSM6DSV16XTR | 1 | yes, 20,119 | $2.86 | arm motion and posture, tap vibration up to 7.68 kHz, ODR-triggered mode for time alignment, and the Qvar input | 0.6 mW (accelerometer, high-performance) to 2 mW (with gyroscope) |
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
| Storage, larger option | microSD socket, 11.4 x 12.0 x 1.42 mm, plus a 32 GB card | Molex 104031-0811 | 1 | yes, 45,684 | $0.68 | about 45 h at full rate, but the socket does not fit the compact module |
| PMIC | charger, two bucks, load switches, fuel gauge | NPM1300-CAAA-R7 (WLCSP) | 1 | yes, 290 | $3.13 | charges the cell from the clip, supplies every chip, switches the pod sensors off. The QFN version is out of stock, and the WLCSP needs Standard assembly |
| Charge and USB clip | printed clip with 4 spring pins on power, ground, USB D+ and D-, onto pads under the module's proximal end | P50 spring pins, as rev C | 4 | bought | | charges and copies recordings off over USB in one step. It fits only with the band off the wrist. It replaced NFC charging for the devkit |
| Cell | thin pouch cell, about 1.5 x 30 x 25 mm, about 100 mAh (to be chosen) | to be chosen | 1 | bought | | the module's battery, about 12 to 14 h of full recording |
| Flex connector | 61-contact FPC, 0.3 mm pitch, 1.0 mm tall | CAX-AFE03-61XMB-1.0H | 1 | yes, 4,644 | $0.31 | 32 EMG lines, bias, 10 grounds, the pod sensor bus and power, 3 spare. The pin list is in devkit_interfaces.md |

## Cost and power

The parts above cost about $92 per devkit with the BMP581s and the MAXM86161, before the main
chip, passives, the cell, the boards and the flex. The two ADS1298s are $40 of that and the optical module $22.

With every sensor running, the band draws an estimated 22 to 25 mW. The single 1.5 mm cell (about
100 mAh) then lasts about 12 to 14 hours, which is enough for a day of recording sessions.

## Open points

- The main chip, after the full-data run.
- The 16-channel electrode layout, and with it the flex, the pod count and the exact connector size.
- How the BMP581 is sealed against the skin through the pod's silicone face.
- The MAXM86161's low stock (57): order it early or design for the MAX86141.
- The pod sensor bus runs on the flex next to the EMG lines, which likely needs a 4-layer flex.
