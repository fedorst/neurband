# Rev D devkit board interfaces

The devkit electronics are two rigid boards joined by a short flat cable (layout D in [the segment study](../../mech/rev_d_devkit/segment_study.py)). The side board folds down along the wrist on the cell side.

- The centre board is the KiCad project [neurband_d_devkit](../../boards/neurband_d_devkit/neurband_d_devkit.kicad_sch). Its three-sheet schematic holds the nRF54LM20B-QGAA and its radio, the nPM1300 power supply, the IMU, the storage and the joint connector J3.
- The EMG side board is the KiCad project [neurband_d_afe](../../boards/neurband_d_afe/neurband_d_afe.kicad_sch). Its two-sheet schematic holds the "Electrode front ends" sheet (U3 and U4, two ADS1298CZXGR in the 8 x 8 mm, 64-ball NFBGA package, Y1, the input resistors and the decoupling), the electrode connector J2 and the joint connector J4.

Reference designators did not change in the split, and no designator appears on both boards. The [mechanical concept](../../mech/rev_d_devkit/devkit16_fit.step) sets the target dimensions. The centre board locates the protected cell, antenna and clip. The EMG side board is fully routed on six copper layers within the 20 × 31.7 mm outline.

## 1. Electrode connector J2: what crosses from the electrode flex to the side board

J2 sits on the EMG side board, along the arm at the board's outer edge (the edge away from the hinge). The electrode flex plugs into it through one 61-contact connector with 0.3 mm pitch,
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

The four BMP581s and two LIS2DW12s share SPI. Centre-board decoder U8 drives the six active-low chip selects that cross J3. The optical module shares the PMIC's I²C bus. AGND and DGND contacts meet the same electrical ground on the side board, which joins the centre board ground through the seven ground contacts of the joint cable. Preserve the indicated analog and digital return paths in the flex layout. Pod daughterboards must isolate push-pull interrupt outputs before joining INT_POD and prevent back-powering when their supply is off.

## 1a. Joint connectors J3 and J4: what crosses between the two boards

Each board carries one 32-contact, 0.5 mm pitch FPC connector on its hinge edge, along the arm. Centre board J3 sits on the left edge (the cell side, x = 82.8 mm in KiCad). Side board J4 sits on the side board's inner edge. Both are HCTL HC-FPC-05-09-32RLTAG (the fab's part C5213761, extended, 3,996 in stock on 29 Nov 2026, $0.21). The part is 18.0 mm wide and 1.0 mm tall, and it accepts a 0.3 mm flat cable with its contacts on either face. The fab's stock has no basic or preferred 0.5 mm FPC connector. [Connector drawing](https://atta.szlcsc.com/upload/public/pdf/source/20221026/52A26161A88FCE07A06989F8D4399614.pdf)

Both connectors sit on the underside of their boards, at the hinge edges, and face each other across the hinge. A straight 32-way cable joins them on the wrist side of the hinge. The cable keeps each wire's position along the arm, so centre J3 pin n meets side J4 pin 33 − n. J4 pin 1 is at the proximal end (y = 91.9 mm in KiCad), so the supplies and the ADC bus sit at the proximal end of the cable and the pod lines at the distal end, beside J2's pod pins. The checker confirms the mapping from the netlists, and the placed pads confirm it on both boards. The table gives both pin numbers. The 32 EMG lines and the bias line never cross the joint. They run only from J2 to the input resistors and the ADCs on the side board. Ground contacts separate the analog supply, the ADC bus, the pod sensor bus, the optical module lines and the pod rails.

| J3 (centre) | J4 (side) | Net | What it carries |
|---|---|---|---|
| 1 | 32 | GND | ground |
| 2 | 31 | VOUTLDO2 | VLED, the switched supply for the optical module's LEDs |
| 3 | 30 | VOUTLDO1 | VDD_POD, the switched 1.8 V pod sensor rail |
| 4 | 29 | GND | ground between the optical module lines and the pod rails |
| 5 | 28 | INT_PPG | interrupt from the optical module |
| 6 | 27 | I2C_SCL | clock line to the optical module |
| 7 | 26 | I2C_SDA | data line to the optical module |
| 8 | 25 | GND | ground between the pod sensor bus and the optical module lines |
| 9 | 24 | INT_POD | shared pod interrupt |
| 10 | 23 | CS_ACC2 | select line for the LIS2DW12 in pod 16 |
| 11 | 22 | CS_ACC1 | select line for the LIS2DW12 in pod 1 |
| 12 | 21 | CS_PRESS4 | select line for the BMP581 in pod 14 |
| 13 | 20 | CS_PRESS3 | select line for the BMP581 in pod 11 |
| 14 | 19 | CS_PRESS2 | select line for the BMP581 in pod 7 |
| 15 | 18 | CS_PRESS1 | select line for the BMP581 in pod 2 |
| 16 | 17 | SPI_MISO | pod sensor bus data from the sensors |
| 17 | 16 | SPI_MOSI | pod sensor bus data to the sensors |
| 18 | 15 | SPI_SCK | pod sensor bus clock |
| 19 | 14 | GND | ground between the ADC bus and the pod sensor bus |
| 20 | 13 | ADC_PWDN | power-down for both ADCs |
| 21 | 12 | ADC_RESET | reset for both ADCs |
| 22 | 11 | ADC_START | conversion start for both ADCs |
| 23 | 10 | ADC_DRDY | data ready from U3 |
| 24 | 9 | ADC_CS2 | select line for U4 |
| 25 | 8 | ADC_CS1 | select line for U3 |
| 26 | 7 | ADC_MISO | ADC SPI data from the ADCs |
| 27 | 6 | ADC_MOSI | ADC SPI data to the ADCs |
| 28 | 5 | ADC_SCK | ADC SPI clock |
| 29 | 4 | GND | ground between the supplies and the ADC bus |
| 30 | 3 | VOUT1 | 1.8 V from BUCK1 for the ADC digital pins and the 2.048 MHz oscillator |
| 31 | 2 | VOUT2 | 3.0 V from BUCK2, filtered on the side board into the ADC analog supply |
| 32 | 1 | GND | ground |
| MP | MP | GND | the connectors' two metal mounting tabs |

Seven of the 32 contacts are ground. Each contact is rated for 0.5 A, which covers the LED pulses on VOUTLDO2. The pod sensor bus, the optical module lines and the pod rails pass through the side board only to reach J2. The pull-up and series resistors for those lines stay on the centre board.

## 2. MCU pin assignments

The QGAA package has 32 GPIOs. The devkit uses 28 for signals and two for the 32.768 kHz crystal. P1.19 (pin 47) and P1.24 (pin 50) are spare. The nPM1300 drives the status LED and reads the wake button on SHPHLD. Firmware receives the button event through the PMIC interrupt. Enable GPIO operation on the two NFC pins before accessing the ADCs. USB, SWD and RF use dedicated pins. [Nordic QGAA reference circuit](https://www.nordicsemi.com/Products/nRF54LM20B/Reference-layout) · [Nordic pin assignments](https://docs.nordicsemi.com/r/bundle/ps_nrf54lm20a/page/chapters/pin.html)

| Function | MCU port and signal |
|---|---|
| I²C and interrupts | P0.03 SCL, P0.04 SDA, P0.06 optical IRQ, P0.07 PMIC IRQ, P0.08 pod IRQ |
| IMU timing | P0.09 IMU_SYNC_REF through R309 (4.7 kΩ) to IMU INT2 |
| ADS1298 SPI | P1.01 CS1, P1.02 CS2, P1.03 MOSI, P1.04 SCK, P1.05 MISO |
| ADS1298 control | P1.00 DRDY from U3, P1.30 START, P1.31 RESET, P2.05 PWDN |
| Pod SPI | P1.06 MISO, P1.07 SCK, P1.09 MOSI |
| Pod decoder | P1.15 = A (least significant bit), P1.16 = B, P1.18 = C, P1.29 = EN (active high) |
| IMU and SD NAND SPI | P2.00 IMU CS, P2.01 SCK, P2.02 MOSI, P2.03 SD CS, P2.04 MISO. IMU INT1 goes to P1.08 |
| Low-frequency crystal | P1.20 XL1, P1.21 XL2 |

### Selecting a pod in firmware

U8 (SN74LVC138ADGVR) and the existing chip-select pull-ups run from the switched 1.8 V pod rail, VOUTLDO1. R318–R321 pull A, B, C and EN low during processor reset. With EN low and the rail on, all six selects are high. Codes 0–3 select PRESS1–PRESS4, code 4 selects ACC1, and code 5 selects ACC2. Outputs for codes 6 and 7 are unconnected. The joint cable carries the same six select signals as before.

Keep EN low while changing the address. Once the rail and address have settled, assert EN, meet the sensor’s chip-select setup time and start SPI. Finish the last clock and meet the sensor’s hold time before clearing EN. Take all four controls low before switching the pod rail off and keep them low until it is powered again. The dedicated IMU sync pulse stays on P0.09. [TI decoder truth table and timing](https://www.ti.com/lit/ds/symlink/sn74lvc138a.pdf)

### Acquisition and recording modes

The product should support switching gesture decoders. The current student takes 16 EMG channels. Future decoders may also use motion, Qvar, pod acceleration, pressure or optical measurements. Each decoder needs a declared input configuration and matching preprocessing. Record candidate streams together, then compare sensor subsets on held-out sessions when choosing a configuration.

U3 records channels 1–8 and U4 records channels 9–16. Each converter takes its eight electrode channels in reverse input order: on U3, electrode channel n (CHn) enters ADC input IN(9 − n), so CH1 is on IN8 and CH8 is on IN1. On U4, CH(8 + n) enters IN(9 − n), so CH9 is on IN8 and CH16 is on IN1. The reversal matches J2's pin order to the BGA's ball rows, so the input lines on the side board do not cross. Firmware must translate electrode n to ADC input 9 − n within each converter for the sample order in each data frame and for every per-channel register setting: CHnSET, RLD_SENSP and RLD_SENSN (the channels averaged into the bias drive), LOFF_SENSP, LOFF_SENSN and LOFF_FLIP (lead-off detection), and the lead-off status bits LOFF_STATP and LOFF_STATN. Each electrode lead passes through its own 10 kΩ resistor. The resistors sit in eight 4-resistor arrays, RN201 to RN208, two channels per array: RN201 holds CH1 and CH2, and RN208 holds CH15 and CH16. The ADCs share a 2.048 MHz oscillator, START, RESET and PWDN. Both return data on MISO under separate chip selects. Read each 27-byte frame before the next 500 µs sample period ends. One bias amplifier on U3 drives J2 pin 20 through 100 kΩ. Keep U4's bias amplifier off and disable both chips' pace and external test outputs. [TI ADS1298 datasheet](https://www.ti.com/lit/ds/symlink/ads1298.pdf)

For motion recordings with hardware sync, have the MCU count EMG data-ready edges and output a reference pulse on P0.09. For example, one pulse per 160 EMG frames gives an 80 ms reference period at 2 kSPS. For an 800 Hz IMU rate this represents 64 IMU samples per pulse. ST specifies a pulse at least 5 µs wide. Verify phase and lost pulses on the bench. For simultaneous Qvar, EMG and motion, run the IMU in its regular mode and timestamp its FIFO against the MCU clock. ST excludes Qvar from ODR-triggered mode. [ST AN5763, section 3.3 and table 15](https://www.st.com/resource/en/application_note/an5763-lsm6dsv16x-6axis-imu-with-embedded-sensor-fusion-ai-qvar-for-highend-applications-stmicroelectronics.pdf)

### Power, storage and dock

- BUCK1 supplies 1.8 V to the MCU, IMU, ADC digital pins and I²C pull-ups. BUCK2 supplies 3.0 V to the SD NAND and the filtered ADC analog rail. A TXU0304 translates the storage SPI signals. Its output enable follows IMU_CS so the translator releases the MCU-side MISO during IMU access. [TI TXU0304](https://www.ti.com/lit/ds/symlink/txu0304.pdf)
- U2 is the 5 × 5 mm nPM1300-QEAA-R7 on the underside. Its 0.5 mm pitch perimeter pads carry the power and control signals. Exposed pad 33 is ground. GPIO1 (pin 8) carries INT_PMIC, SDA is pin 13, and SCL is pin 14. [Nordic QFN32 pin assignments](https://docs.nordicsemi.com/r/bundle/ps_npm1300/page/pin.html-qfn32)
- LSOUT1 switches the 1.8 V pod rail. LSOUT2 switches VSYS to the optical LEDs. Verify the optical module's 3.0 V minimum at the end of discharge under an LED pulse. [Optical module](https://www.analog.com/en/products/maxm86161.html) · [PMIC reference circuit](https://www.nordicsemi.com/Products/nPM1300/Development-resources)
- The off-wrist clip contacts are TP1 VBUS, TP2 USB D−, TP3 USB D+ and TP4 ground. D1 clamps both data lines. TP5–TP8 provide SWCLK, SWDIO, reset and target voltage for a separate debug fixture.

## 3. Board outline and zones

| Item | Value |
|---|---|
| Centre board | 34.4 mm across the wrist x 31.7 mm along the arm, 1.0 mm thick, corners rounded with a 2.1 mm radius. KiCad outline x 82.8 to 117.2 mm, y 84.15 to 115.85 mm |
| Side board | W_side = 20.0 mm across the wrist x 31.7 mm along the arm, 1.0 mm thick, corners rounded with a 2.1 mm radius. KiCad outline x 62.8 to 82.8 mm, y 84.15 to 115.85 mm, with the hinge edge at x = 82.8 mm. [segment_geom.py](../../mech/rev_d_devkit/segment_geom.py) with layout D at a 20 mm side board folds it 128° to 138° to the centre board on the S, M and L wrists |
| Side board underside | the gap to the skin, at its smallest over the S, M and L wrists, is 3.66 mm at the hinge edge, 2.32 mm 4 mm in, 1.35 mm 8 mm in, 0.78 mm 12 mm in, 0.74 mm 14 mm in, 0.83 mm 16 mm in and 1.46 mm at the outer edge. With 0.2 mm margin, parts 1.0 mm tall fit within about 8 mm of the hinge, 0402 resistors (0.40 mm) fit everywhere, and 0402 capacitors (0.55 mm) fit everywhere except 12.5 to 15.5 mm from the hinge |
| Hinge | the centre board's left edge (x = 82.8 mm) and the side board's inner edge. J3 sits on the centre board's underside at that edge and J4 on the side board's underside at its inner edge, so the flat cable bends on the wrist side of the hinge. The flatter wrist model gives 3.7 to 4.3 mm under the centre board's edges |
| Centre board layer stack | Six copper layers, 1.0 mm nominal thickness, with ground on In1.Cu. The physical dielectric schedule needs confirmation from the fab. |
| Side board layer stack | Six copper layers, 1.0 mm nominal finished thickness. In1.Cu carries ground. The saved KiCad material stack still contains the four-layer dielectric schedule and needs the fab’s six-layer values before fabrication. |
| Antenna feed | The 50 Ω target uses a 0.38 mm top-layer feed over In1.Cu, retained from the four-layer design. Verify the width and coplanar clearance for the final six-layer stack. |
| Module | 37 x 34.3 mm, 9.2 mm above the skin at the top, curved underside carrying the pads of pods 3 to 6 |
| Electrode connector J2 | on the side board, along the arm at its outer edge. The flex tail enters it from the side of the module |
| Cell | DNK 251522, 80 mAh. Reserve 25 × 15 × 2.5 mm on the left side, plus 0.30 mm for swelling and 0.25 mm beneath for retention and insulation. The pack outline includes the folded tabs and protection board. |
| Antenna zone | TI SWRA117D printed antenna along the proximal right edge. The copper exclusion spans all six layers. Characterize and tune the antenna with the enclosure, flex, cell and a wrist present. |
| Under the cell | Top-side component exclusion over the entire pack on the centre board. The two ADCs are on the side board. |
| Centre board underside | with the flatter wrist model, the gap to the skin, at its smallest over the S, M and L wrists, is 3.66 mm at the left edge, 2.21 mm 5 mm in, 1.26 mm 10 mm in, 0.75 mm in the middle (17 mm in), 1.20 mm 24 mm in and 3.52 mm at the right edge. With 0.2 mm margin: 0402 parts fit everywhere, 0.8 mm parts fit within 12 mm of the left edge (x ≤ 94.8 mm) or from x ≥ 105.3 mm, and 1.0 mm parts fit within 10.5 mm of the left edge (x ≤ 93.3 mm) or from x ≥ 106.8 mm |
| Charge and USB clip | four pads on the underside at the proximal end, outside the antenna zone (power, ground, USB D+ and D-). A printed clip with four spring pins snaps onto the module's proximal end, which it can only do with the band off the wrist |

## 4. Battery and fit

The battery drawing gives 24 ± 1 mm protected length, 15 mm width and 2 mm thickness. The catalogue gives 2.5 mm thickness for the same part. The fit model uses the larger value. The drawing specifies 100 mm leads. The trial installation uses shortened leads to the three solder holes at J1. Confirm lead gauge, exit direction, bend radius, thermistor availability and maximum protected head thickness on a physical sample. Stock, price and minimum order are unconfirmed. [Pack drawing](https://www.fpbattery.com/wp-content/uploads/2024/06/fpbattery-251522-3.7V-80mAh-Lithium-Polymer-Battery-Specification.pdf) · [Supplier catalogue](https://www.fpbattery.com/ultra-small-lithium-polymer-battery/)

FreeCAD measured 0.259 mm between the housing and a pack enlarged by 0.30 mm in thickness, 0.50 mm from the pack to the antenna courtyard, and 1.20 mm to the closed flex connector. The two trial insulated leads clear each other by 0.40 mm. These are nominal design clearances. The inner housing comes from the existing full-band STEP. The board outline and connector and clip positions come from KiCad. The mechanical check uses the specified 1.0 mm board and board-top datum. The printed shell still needs openings for the clip contacts and flex, plus latch access and lead strain relief. [Floorplan assembly](../../mech/rev_d_devkit/floorplan.step) · [FreeCAD fit check](../../mech/rev_d_devkit/floorplan.py)

The cell's charge limit is 40 mA at 4.2 V. Its recommended rate is 16 mA. The nPM1300 minimum and default is 32 mA, within the absolute charge-rate limit. Qualify 32 mA with temperature sensing on the cell. J1 pin 1 is ground, pin 2 is the thermistor and pin 3 is protected battery positive. [Battery limits](https://www.fpbattery.com/wp-content/uploads/2024/06/fpbattery-251522-3.7V-80mAh-Lithium-Polymer-Battery-Specification.pdf) · [Nordic charger configuration](https://docs.nordicsemi.com/r/bundle/ps_npm1300/page/chapters/charger.html-charging-current)

At 3.7 V and 80 mAh, 85% usable energy gives 252 mWh. The loads below are estimates. Oscillator current and storage writes are two outstanding measurements. [Clock specification](https://datasheet.lcsc.com/datasheet/pdf/b336a5b52993e15e0134a8f3d7decec7.pdf)

| Use | Estimated load | Estimated runtime |
|---|---|---|
| Full recording | 22–25 mW | 10.1–11.4 h |
| Full recording and streaming | 25–30 mW | 8.4–10.1 h |
| EMG and IMU, decoding on the band | 15 mW | 16.8 h |

## 5. Automated electrical checks

From the repository root, run `python3 boards/neurband_d_devkit/check_design.py` with Backplane KiCad 10.99.0-bp.4 on PATH. GitHub Actions runs the same command for pushes and pull requests changing this board. The checker exports both schematics and the centre board's PCB positions on every run. It checks that every J3 contact meets the J4 contact with the same net (J3 pin n against J4 pin 33 − n), that both connectors' mounting tabs are on ground, and that no EMG line reaches J4. It then joins the two netlists through the cable and checks the circuit as one. Six mechanical anchors on the centre board have fixed positions, orientations and board sides. The anchor check covers the centre board only. It checks all 32 electrode leads on both sides of their input resistors, all six pod selects, power domains, ADC and sensor buses, USB polarity, LED colours and regulator programming resistors. It also swaps the first ADC's P and N pins in a disposable netlist and checks that the test fails. [Check script](../../boards/neurband_d_devkit/check_design.py) · [CI workflow](../../.github/workflows/rev-d-electrical.yml)

The side board's ERC baseline has zero errors and 12 accepted warnings. The centre board's ERC must be clean. The 12 warnings concern two ADS1298s. On each, the four unused GPIOs go to digital ground, and the two unused pace/test pins go to AVDD. The checker allows only those warning endpoints and independently checks their actual rails. Keep the pace output drivers disabled and the GPIOs as inputs in firmware. [TI ADS1298 pin table and GPIO section](https://www.ti.com/lit/ds/symlink/ads1298.pdf)

LD1 pin 1 is the common anode on VSYS. Pins 2, 3 and 4 go to the red, blue and green channels respectively. These match PMIC LED2, LED0 and LED1. Both regulator inductor footprints use the Nordic reference land pattern. AE1 uses the printed TI antenna and SW1 the PTS810 footprint. [LED package and land pattern](https://www.kingbrightusa.com/images/catalog/SPEC/APHF1608LSEEQBDZGKC.pdf) · [TI printed antenna](https://www.ti.com/lit/an/swra117d/swra117d.pdf)

## Open points

- Set the flat cable's length from the placed J3 and J4 and the fold: 32 ways, 0.5 mm pitch, 0.3 mm thick. Both connectors take contacts on either face.
- Move the battery leads in mech/rev_d_devkit/floorplan.py to J1's new place at the distal end of the cell.
- Check design rules, plane continuity, grounding and the RF return path on both boards after routing.
- Check a physical protected pack and thermistor, clip current limit, enclosure openings, and the mating flex and latch travel.
- Design the small pod sensor boards and their attachment, and test the BMP581 seal against the silicone face. [Single-pod fixture, SPI wiring and trial protocol](pressure_trial/index.html).
