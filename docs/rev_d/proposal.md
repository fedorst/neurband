# Rev D proposal: newer parts, live decoding on the band, longer battery life

This is a proposal written on 16 Nov 2026. Nothing here is built or measured. Currents marked E are
engineering estimates from datasheet figures. They have the same standing as the rev C
estimates in [signal_chain.md](../science/signal_chain.md).

## Goal

Rev C streams every sample to a PC. The PC records it, and gestures are classified offline.
Rev D should decode gestures live, first on the PC and then on the band itself. When the band
decodes, it only needs to send gesture events, and most of the radio time goes away. That
saving buys either a longer runtime or a smaller, lighter cell.

## Live decoding on the PC (done in this branch)

`analysis/live.py` decodes the existing rev C stream in real time. It uses causal
Butterworth filters with mains notches and the 200 ms window every 50 ms of the offline
pipeline. It also reuses the offline features and LDA model. Smoothing and hysteresis turn
the class probabilities into gesture start and end events.

```
python3 -m analysis live-train data/s1.npz data/s2.npz --out model.npz
python3 -m analysis live model.npz --replay data/s3.npz           # no hardware
python3 host/neurband_ble.py --decode model.npz --events-udp 5007 # with the band
python3 host/neurband_ble.py --decode model.npz --keys fist=space # press keys (needs pynput)
```

On synthetic data (`analysis synth`, protocol basic), the model was trained on two
donnings and tested on a third. It found 57 of 60 movements and gave 3 of them the wrong
label. It also made 15 false starts. Most of those were switches between similar postures
during a held movement, such as open and wrist extension. The median latency from the
true onset was 310 ms, and each decision took 0.2 ms on a laptop. Synthetic data says
nothing about real wrists. The first recordings on hardware will set `--p-on`, `--confirm`
and `--smooth`.

The model is small, so the band can run it too. An LDA over 5 features on 8 channels for
7 classes is a 7 × 40 matrix, 40 means and 7 offsets. The filter is 12 biquads per channel.

## Part changes

| Block | Rev C | Rev D proposal | Why | In the fab's stock (15 Nov 2026) |
|---|---|---|---|---|
| SoC | nRF52832, internal LDO only | nRF54L15 (or nRF54L10), with its DC/DC inductor fitted | It is the same 6 × 6 mm QFN-48 size. RAM grows from 64 KB to 256 KB (192 KB on the L10), and rev C firmware already uses 94 % of its RAM. The CPU is a 128 MHz Cortex-M33. Nordic lists radio currents of 4.8 mA TX at 0 dBm and 3.4 mA RX. | nRF54L10: yes, $3.83, 148 pcs. nRF54L15: no |
| SoC, later | | nRF54LM20B, which has the Axon NPU | Only needed for Meta-style deep models (handwriting, typing). LDA and logistic regression do not need it. It has been available from Nordic since Q2 2026. | No |
| PMIC | TP4054 charger and XC6206 3.3 V LDO | nPM1300: charger, two bucks, two LDO/load switches, fuel gauge and ship mode | The XC6206 at 3.3 V drops out while the cell still holds charge. The nPM1300 can run the ADS1298 at 3.0 V, can switch the AFE off, and reports state of charge. The nPM1304 (charges at 4 to 100 mA) suits a 50 to 130 mAh cell better but is not stocked. | nPM1300: yes, $3.13, WLCSP (needs Standard assembly) |
| IMU | LSM6DSL | LSM6DSV16X | Same 2.5 × 3 mm LGA-14 package (check the pinout). It has a machine-learning core and finite-state machine that can wake the band on wrist motion, so the AFE can sleep. | Yes, $2.94 |
| AFE | ADS1298 | Keep the ADS1298 | TI's AFE1598 (Dec 2025) is the only new 8-channel biopotential AFE found. It lists 0.37 mW per channel against 0.75 mW for the ADS1298. Its noise is given only in a 150 Hz band, it needs an extra 1.8 V supply, and Mouser lists it at $49.51 per reel with none in stock. Re-check it for rev E. | ADS1298: yes. AFE1598: no |
| Charging | 2-pin magnetic connector | NFC wireless charging, ROHM ML7671 receiver (250 mW, NFC Forum WLC 2.0) | Rev C's own safety review says a charging cable is a galvanic path to the skin. With wireless charging there is no conductor between the charger and the band, and the case can be sealed. It needs a separate charger pad built around the ML7670. | Check stock |
| Cell | 401223, ~130 mAh | 130 mAh for ~2.5× the runtime, or ~60 mAh at the rev C runtime | See the power estimate. Silicon-anode wearable cells (LeydenJar with Highpower) are sampling in 2026 and enter volume production in 2027. | Bought off the shelf |

## Power estimate (E)

| Load | Rev C, streaming | Rev D, decoding on the band |
|---|---|---|
| ADS1298, 8 channels, 0.75 mW each | ~2 mA | ~2 mA (~1 mA with the AFE1598) |
| SoC CPU: 4 kSPS FIR, filters, features | 1 to 3 mA (no DC/DC) | ~0.5 mA (DC/DC, faster core) |
| Radio | 2 to 5 mA (256 kbit/s of samples) | ~0.05 mA (events and keep-alive) |
| IMU | ~0.6 mA | ~0.3 mA |
| LED, regulators, leakage | ~0.5 mA | ~0.2 mA |
| Total | 8 to 15 mA (rev C's own estimate) | about 3 to 4 mA |
| Runtime on 130 mAh (~110 mAh usable) | ~12 h | about 30 h |

Raw streaming stays as a mode for recording training data. In that mode, the runtime is
close to rev C's, a little longer because of the DC/DC and the lower radio current.

## Smaller changes to rev C that need no new chips

- Fit the nRF52832's DC/DC inductors (10 µH and 15 nH on DCC). The rev C BOM has none, so
  the radio and CPU run from the internal LDO at about twice the current.
- Run the PC decoder above on the rev C band as it is.

## Firmware for on-band decoding

1. Port `firmware_c` to the nRF54L15 in Zephyr (board overlay, SPIM and GPIOTE instances).
2. Add `live-export` to write the model and filter as a C header. Run the same causal
   filter, features and LDA in the `proc` thread every 50 ms.
3. Add a BLE HID service, so a phone or PC sees the band as a keyboard or mouse without
   the dongle. Keep the raw-stream service for recordings.
4. Check the C decoder against `analysis/live.py` on the same recording, event by event.

## Mass

Rev C's estimate is about 15 g. The cell is about 3 g of that. A 60 mAh cell would save
about 1.5 g and about 1 mm of module height. NFC charging removes the magnetic connector and
its pocket in the end wall.

## Sources

- nRF54L15 radio currents: <https://www.nordicsemi.com/Products/nRF54L15>
- nRF54LM20B and the Axon NPU: <https://www.nordicsemi.com/Products/nRF54LM20B>, <https://www.cnx-software.com/2026/01/07/nordic-semi-nrf54lm20b-wireless-soc-integrates-128-mhz-axon-npu-for-edge-ai-workloads/>
- nPM1304: <https://www.nordicsemi.com/Nordic-news/2025/07/Nordic-Semiconductor-announces-highly-integrated-nPM1304-Power-Management-IC>
- AFE1598: <https://www.ti.com/product/AFE1598>
- ROHM ML7670/ML7671: <https://www.eenewseurope.com/en/rohm-targets-smart-rings-with-ultra-compact-nfc-wireless-power-chipset/>
- LSM6DSV16X: <https://www.allaboutcircuits.com/news/stmicro-unveils-6-axis-imu-with-embedded-sensor-fusion-and-ai/>
- LeydenJar silicon anode: <https://battery-tech.net/battery-markets-news/leydenjar-and-highpower-partner-on-silicon-anode-li-ion-cells/>
