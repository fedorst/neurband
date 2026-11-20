# Rev D devkit main-board interfaces

The [four-sheet schematic](../../boards/neurband_d_devkit/neurband_d_devkit.kicad_sch) captures the nRF54LM20B-QGAA, power supply, two ADS1298s, flex connector, IMU and storage. The [mechanical concept](../../mech/rev_d_devkit/devkit16_fit.step) sets the target dimensions. PCB placement and the electrode flex are still open.

## 1. Flex connector: what crosses from the electrode flex to the main board

The electrode flex plugs into the main board through one 61-contact connector with 0.3 mm pitch,
19.90 ± 0.10 mm wide (CAX-AFE03-61XMB-1.0H in the fab's stock, 1.0 mm tall). Each pin is one wire.
The order keeps the 32 EMG lines in one block, with ground lines between groups of channels, and
the digital lines in a separate block behind two ground lines. That keeps the fast-switching
digital wires away from the microvolt EMG wires. Each channel's P and N lines sit next to each
other to reduce differential pickup. The odd and even solder tails alternate between two rows. The numbered contacts in the table follow the manufacturer's drawing. [Connector drawing, page 1](https://datasheet.lcsc.com/datasheet/pdf/21315e208d3a783ab3f29e766cf5faa3.pdf)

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
| 20 | BIAS | shared bias from U3 through R236 (100 kΩ) to the 16 middle pads |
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
| 53 | INT_POD | shared active-low interrupt, with each daughterboard releasing the line at reset |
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

The four BMP581s and two LIS2DW12s share SPI with six direct chip selects. The optical module shares the PMIC's I²C bus. AGND and DGND contacts meet the same electrical ground on the main board. Preserve the indicated analog and digital return paths in the flex layout. Pod daughterboards must isolate push-pull interrupt outputs before joining INT_POD and prevent back-powering when their supply is off.

## 2. MCU pin assignments

The QGAA package has 32 GPIOs. The devkit uses 30 for signals and two for the 32.768 kHz crystal. The nPM1300 drives the status LED and reads the wake button on SHPHLD. Firmware receives the button event through the PMIC interrupt. Enable GPIO operation on the two NFC pins before accessing the ADCs. USB, SWD and RF use dedicated pins. [Nordic QGAA reference circuit](https://www.nordicsemi.com/Products/nRF54LM20B/Reference-layout) · [Nordic pin assignments](https://docs.nordicsemi.com/r/bundle/ps_nrf54lm20a/page/chapters/pin.html)

| Function | MCU port and signal |
|---|---|
| I²C and interrupts | P0.03 SCL, P0.04 SDA, P0.06 optical IRQ, P0.07 PMIC IRQ, P0.08 pod IRQ |
| IMU timing | P0.09 IMU_SYNC_REF through R309 (4.7 kΩ) to IMU INT2 |
| ADS1298 SPI | P1.01 CS1, P1.02 CS2, P1.03 MOSI, P1.04 SCK, P1.05 MISO |
| ADS1298 control | P1.00 DRDY from U3, P1.30 START, P1.31 RESET, P2.05 PWDN |
| Pod SPI | P1.06 MISO, P1.07 SCK, P1.09 MOSI |
| Pod selects | P1.15, P1.16, P1.18, P1.19 for pressure sensors 1–4. P1.26 and P1.29 for accelerometers 1 and 2 |
| IMU and SD NAND SPI | P2.00 IMU CS, P2.01 SCK, P2.02 MOSI, P2.03 SD CS, P2.04 MISO. IMU INT1 goes to P1.08 |
| Low-frequency crystal | P1.20 XL1, P1.21 XL2 |

### Acquisition and recording modes

U3 records channels 1–8 and U4 records channels 9–16. Each electrode lead passes through its own 10 kΩ resistor. The ADCs share a 2.048 MHz oscillator, START, RESET and PWDN. Both return data on MISO under separate chip selects. Read each 27-byte frame before the next 500 µs sample period ends. One bias amplifier on U3 drives J2 pin 20 through 100 kΩ. Keep U4's bias amplifier off and disable both chips' pace and external test outputs. [TI ADS1298 datasheet](https://www.ti.com/lit/ds/symlink/ads1298.pdf)

For motion recordings with hardware sync, have the MCU count EMG data-ready edges and output a reference pulse on P0.09. For example, one pulse per 160 EMG frames gives an 80 ms reference period at 2 kSPS. For an 800 Hz IMU rate this represents 64 IMU samples per pulse. ST specifies a pulse at least 5 µs wide. Verify phase and lost pulses on the bench. For simultaneous Qvar, EMG and motion, run the IMU in its regular mode and timestamp its FIFO against the MCU clock. ST excludes Qvar from ODR-triggered mode. [ST AN5763, section 3.3 and table 15](https://www.st.com/resource/en/application_note/an5763-lsm6dsv16x-6axis-imu-with-embedded-sensor-fusion-ai-qvar-for-highend-applications-stmicroelectronics.pdf)

### Power, storage and dock

- BUCK1 supplies 1.8 V to the MCU, IMU, ADC digital pins and I²C pull-ups. BUCK2 supplies 3.0 V to the SD NAND and the filtered ADC analog rail. A TXU0304 translates the storage SPI signals. Its output enable follows IMU_CS so the translator releases the MCU-side MISO during IMU access. [TI TXU0304](https://www.ti.com/lit/ds/symlink/txu0304.pdf)
- LSOUT1 switches the 1.8 V pod rail. LSOUT2 switches VSYS to the optical LEDs. Verify the optical module's 3.0 V minimum at the end of discharge under an LED pulse. [Optical module](https://www.analog.com/en/products/maxm86161.html) · [PMIC reference circuit](https://www.nordicsemi.com/Products/nPM1300/Development-resources)
- The off-wrist clip contacts are TP1 VBUS, TP2 USB D−, TP3 USB D+ and TP4 ground. D1 clamps both data lines. TP5–TP8 provide SWCLK, SWDIO, reset and target voltage for a separate debug fixture.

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

## 4. Earlier power and runtime estimates

The table assumes about 315 mWh usable from a nominal 100 mAh cell. The oscillator family is specified up to 4 mA at 1.8 V and 15 pF, or 7.2 mW alone. Confirm the exact oscillator current, storage write duty cycle and cell capacity before using these runtimes as a specification. [Oscillator datasheet](https://datasheet.lcsc.com/datasheet/pdf/b336a5b52993e15e0134a8f3d7decec7.pdf)

| Use | Power | Runtime on one 1.5 mm cell (about 100 mAh) |
|---|---|---|
| Everything recording at full rate | 22 to 25 mW | about 12 to 14 h |
| The same, plus streaming EMG to the PC for the full model | 25 to 30 mW | about 10 to 12 h |
| EMG and IMU only, decoding on the band | about 15 mW | about 20 h |

## Schematic checks on 20 November 2026

KiCad exported 161 components and 180 nets across four sheets. The exported netlist passed checks of all 32 flex-to-resistor connections, all 32 resistor-to-ADC inputs, the six direct pod selects, 40 control and data nets, and ten power domains. The connections among 97 MCU reference-design pads match Nordic's PCB netlist, including both grounded 32 MHz crystal case pads.

ERC reports 19 errors, all for power nets without a declared source. They include clip and cell power, filtered rails and internal regulator nodes that the imported symbols model as inputs. Resolve the pin types and identify the source at each rail before layout. The 117 warnings comprise 99 missing source-library links for embedded Nordic symbols, nine off-grid endpoints, five isolated labels on reserved PMIC pins and four footprint links (LD1, J1, L101 and L102). The RF antenna and user switch also need footprints.

## Open points

- The exact cell: a 1.5 mm cell of about 30 x 25 mm, chosen from what can be bought.
- How the pod sensor boards attach: small rigid boards, assembled with the main board order and
  soldered onto pads on the flex by their edge pads.
- The BMP581's sealing against the skin through the pod's silicone face.
- Select the cell, NTC, charge current, cutoff voltage and off-wrist clip current limit as a set.
- Choose the printed antenna and its board/ground geometry, confirm the wake-switch footprint and verify the connector footprint against a mating flex.
- Resolve the Nordic reference-library and power-source ERC findings before board placement. Check the regulator passives against the manufacturer's land patterns.
