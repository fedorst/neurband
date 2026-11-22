# First open-air pressure recording

For one off-wrist run, use a Bosch **Application Board 3.1**, a **BMP581 Shuttle Board 3.0** (shuttle ID 0x1B3) and a USB data cable with a **Micro-B** plug at the board end. The nRF52840 on the application board is the bench controller. The shuttle carries the pressure sensor and plugs into the controller's keyed-by-layout, unequal-length header rows. USB supplies power and carries data. The controller supplies 1.8 V to the shuttle and provides the four SPI connections through its socket. The Rev D main board, battery and adhesive are unnecessary for this first trace. The controller is wider than the trial shoe. A wearable backing plate, strain relief and battery-only logging are separate steps. [Bosch controller user guide, §§3.2, 5 and 7](https://www.bosch-sensortec.com/media/boschsensortec/downloads/software/application_board_1/application_board_3_2/ab3-1_user_guide.pdf) · [Bosch shuttle drawing](https://www.bosch-sensortec.com/media/boschsensortec/downloads/shuttle_board_flyer/application_board_3_1/bst-bmp581-sf000.pdf)

1. On an x86-64 Linux PC with Git, GNU Make, curl, sha256sum and a C compiler, build from this repository. The Makefile fetches pinned Bosch sources and their Linux COINES USB library, and checks file hashes before linking. Linux also needs the standard runtime libraries for libudev and libdbus.
2. With USB disconnected, align the shuttle as shown in the user guide and seat both connector rows. Leave the sensor port open to room air. Connect USB to the PC and close other Bosch applications using the board. Use Bosch's COINES bridge firmware and Linux USB/serial permissions if the board is not recognized. The capture command does not flash the board. [COINES setup](https://github.com/boschsensortec/COINES_SDK)
3. From the repo root, run the following. The session directory must be a new path. The binary checks the shuttle ID, configures both rails, runs the BMP5 driver initialization and checks the sensor and its effective settings before recording.

```sh
make -C extra/pressure_bench
extra/pressure_bench/build/record ~/bmp581-open-air-01 60
uv run --with matplotlib python extra/pressure_bench/plot.py ~/bmp581-open-air-01
```

Open `pressure.png` in the session directory. The upper trace shows pressure change from the first second. The lower plot shows time between reads. Compare absolute pressure in `samples.csv` with a local absolute-pressure reference if available. At 50.056 Hz, 60 seconds gives roughly 3,000 samples at 20 ms spacing. Save the open-air recording before fitting the gasket or touching the diaphragm. Next use the sealed-versus-vented procedure in the [pressure-pod guide](../../docs/rev_d/field-guide.html#pod-bench).

## What is recorded

The logger polls the new-data status and burst-reads temperature and pressure using Bosch's BMP5 SensorAPI. It requests SPI mode 0 at 1 MHz, normal mode, ×4 pressure oversampling, ×1 temperature oversampling and no IIR smoothing. Each CSV time is elapsed monotonic **PC** time immediately after the USB-backed read. USB latency contributes to the timing plot. The sequence number counts host output rows. Repeated numerical values can be real. The data-ready check avoids intentionally re-reading old samples, but a missed conversion cannot always be detected. Intervals over 30 ms get a `long_gap` flag. [Sensor driver and examples](https://github.com/boschsensortec/BMP5_SensorAPI/tree/3bd7c260419e4d08d7fa28343f27e0e6dd276411)

`session.txt` contains the board and chip identification, requested supply and clock settings, read-back rate and oversampling codes, and completion status. The CSV keeps raw pressure in Pa and temperature in °C. An SPI error or a one-second data-ready timeout ends the capture with a diagnostic CSV row. Interruption preserves partial files. If it fails, use another directory when retrying. A completed capture with large gaps needs investigation before interpreting short pressure events. Use the pressure-pod guide's separate battery-only protocol for wear trials.
