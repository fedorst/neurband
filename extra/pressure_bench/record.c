/* Off-wrist BMP581 capture via Bosch's USB-to-SPI firmware. */
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <inttypes.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
#include "bmp5.h"
#include "coines.h"

static const uint8_t cs = COINES_SHUTTLE_PIN_7; /* shuttle P2.1 */
static volatile sig_atomic_t stopped;

static void stop(int signal_number) { (void)signal_number; stopped = 1; }

static int64_t clock_us(void)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t) != 0) { perror("clock_gettime"); exit(1); }
    return (int64_t)t.tv_sec * 1000000 + t.tv_nsec / 1000;
}

static int8_t read_spi(uint8_t reg, uint8_t *data, uint32_t len, void *ctx)
{
    (void)ctx;
    return coines_read_spi(COINES_SPI_BUS_0, cs, reg, data, (uint16_t)len);
}

static int8_t write_spi(uint8_t reg, const uint8_t *data, uint32_t len, void *ctx)
{
    (void)ctx;
    return coines_write_spi(COINES_SPI_BUS_0, cs, reg, (uint8_t *)data, (uint16_t)len);
}

static void delay_us(uint32_t us, void *ctx)
{
    (void)ctx;
    struct timespec t = {us / 1000000, (us % 1000000) * 1000};
    while (nanosleep(&t, &t) < 0 && errno == EINTR && !stopped) {}
}

static int checked(const char *what, int rc)
{
    if (rc) fprintf(stderr, "%s failed (%d)\n", what, rc);
    return rc;
}

static int configure(struct bmp5_dev *dev, struct bmp5_osr_odr_press_config *cfg, FILE *log)
{
    struct bmp5_iir_config bypass = {0};
    struct bmp5_int_source_select sources = {.drdy_en = BMP5_ENABLE};
    struct bmp5_osr_odr_eff effective = {0};
    struct bmp5_osr_odr_press_config actual = {0};
    if (checked("SPI mode 0", coines_config_spi_bus(COINES_SPI_BUS_0, COINES_SPI_SPEED_1_MHZ, COINES_SPI_MODE0)) ||
        checked("CS idle high", coines_set_pin_config(cs, COINES_PIN_DIRECTION_OUT, COINES_PIN_VALUE_HIGH)))
        return 1;
    if (checked("1.8 V shuttle rails", coines_set_shuttleboard_vdd_vddio_config(1800, 1800))) return 1;
    delay_us(100000, NULL);
    if (checked("sensor init and NVM status", bmp5_init(dev))) return 1;
    fprintf(log, "chip_id=0x%02x\n", dev->chip_id);
    if (dev->chip_id != 0x50) { fprintf(stderr,"Expected BMP581 chip ID 0x50\n"); return 1; }
    if (checked("standby", bmp5_set_power_mode(BMP5_POWERMODE_STANDBY, dev)) ||
        checked("sample rate and oversampling", bmp5_set_osr_odr_press_config(cfg, dev)) ||
        checked("filter bypass", bmp5_set_iir_config(&bypass, dev)) ||
        checked("interrupt pad", bmp5_configure_interrupt(BMP5_PULSED, BMP5_ACTIVE_HIGH, BMP5_INTR_PUSH_PULL, BMP5_INTR_ENABLE, dev)) ||
        checked("data-ready status", bmp5_int_source_select(&sources, dev)) ||
        checked("normal mode", bmp5_set_power_mode(BMP5_POWERMODE_NORMAL, dev))) return 1;
    delay_us(50000, NULL);
    if (checked("settings read-back", bmp5_get_osr_odr_press_config(&actual, dev)) ||
        checked("effective settings", bmp5_get_osr_odr_eff(&effective, dev)) ||
        checked("filter read-back", bmp5_get_iir_config(&bypass, dev))) return 1;
    fprintf(log, "odr_code=%u\npressure_enabled=%u\neffective_osr_p_code=%u\neffective_osr_t_code=%u\nrate_valid=%u\niir_p_code=%u\niir_t_code=%u\n",
            actual.odr, actual.press_en, effective.osr_p_eff, effective.osr_t_eff,
            effective.odr_is_valid, bypass.set_iir_p, bypass.set_iir_t);
    if (!effective.odr_is_valid || !actual.press_en || actual.odr != cfg->odr ||
        effective.osr_p_eff != cfg->osr_p || effective.osr_t_eff != cfg->osr_t ||
        bypass.set_iir_p || bypass.set_iir_t) {
        fprintf(stderr,"Sensor read-back differs from requested configuration\n"); return 1;
    }
    return 0;
}

static int capture(FILE *csv, FILE *log, struct bmp5_dev *dev,
                   const struct bmp5_osr_odr_press_config *cfg, long seconds)
{
    const int64_t start = clock_us();
    int64_t last = start;
    unsigned rows = 0, samples = 0, gaps = 0;
    int result = 0;
    fprintf(csv, "seq,t_read_us,pressure_pa,temp_c,status\n");
    while (!stopped && clock_us() - start < seconds * INT64_C(1000000)) {
        uint8_t status = 0;
        struct bmp5_sensor_data data = {0};
        const char *failure = NULL;
        if (checked("read data-ready status", bmp5_get_interrupt_status(&status, dev)))
            failure = "status_read_error";
        else if (!(status & BMP5_INT_ASSERTED_DRDY)) {
            if (clock_us() - last > 1000000) failure = "no_new_sample";
            else { delay_us(1000, NULL); continue; }
        } else if (checked("read sample", bmp5_get_sensor_data(&data, cfg, dev)))
            failure = "sample_read_error";
        int64_t now = clock_us();
        if (failure) {
            fprintf(csv, "%u,%" PRId64 ",,,%s\n", rows, now-start, failure);
            fprintf(stderr, "Capture stopped: %s\n", failure);
            result = 1;
            break;
        }
        int gap = samples > 0 && now-last > 30000;
        gaps += gap;
        if (fprintf(csv, "%u,%" PRId64 ",%.4f,%.5f,%s\n", rows++, now-start,
                    data.pressure, data.temperature, gap ? "long_gap" : "ok") < 0) {
            perror("write samples.csv"); result = 1; break;
        }
        samples++;
        last = now;
    }
    fprintf(log, "samples=%u\nlong_gaps=%u\ninterrupted=%d\n", samples, gaps, (int)stopped);
    fprintf(stderr, "%u samples, %u intervals over 30 ms\n", samples, gaps);
    return result || stopped || !samples;
}

int main(int argc, char **argv)
{
    char *end;
    long seconds = argc == 3 ? strtol(argv[2], &end, 10) : 60;
    if (argc < 2 || argc > 3 || (argc == 3 && *end) || seconds < 1 || seconds > 86400) {
        fprintf(stderr, "Usage: %s NEW_SESSION_DIR [SECONDS, default 60]\n", argv[0]); return 2;
    }
    if (access(argv[1], F_OK) == 0) { fprintf(stderr,"Session path already exists\n"); return 2; }
    if (checked("USB connection (check cable, permissions and COINES bridge)", coines_open_comm_intf(COINES_COMM_INTF_USB, NULL))) return 1;
    int rc = 1, rails = 0;
    FILE *log = NULL, *csv = NULL;
    struct coines_board_info board = {0};
    struct bmp5_dev dev = {.intf=BMP5_SPI_INTF, .read=read_spi, .write=write_spi, .delay_us=delay_us, .intf_ptr=&board};
    struct bmp5_osr_odr_press_config cfg = {.osr_t=BMP5_OVERSAMPLING_1X, .osr_p=BMP5_OVERSAMPLING_4X,
                                            .odr=BMP5_ODR_50_HZ, .press_en=BMP5_ENABLE};
    signal(SIGINT, stop); signal(SIGTERM, stop);
    if (checked("board info", coines_get_board_info(&board))) goto done;
    if (board.shuttle_id != 0x1b3) { fprintf(stderr,"Expected shuttle 0x1b3, found 0x%x\n",board.shuttle_id); goto done; }
    if (mkdir(argv[1], 0755) || chdir(argv[1])) { perror("create session"); goto done; }
    log = fopen("session.txt", "wx");
    if (!log) { perror("session.txt"); goto done; }
    fprintf(log, "host_clock=CLOCK_MONOTONIC since capture start\nrequested_seconds=%ld\nboard_type=%u\nboard_hw=%u\nboard_fw=%u\nshuttle_id=0x%x\nvdd_mv=1800\nvddio_mv=1800\nspi_hz_requested=1000000\n",
            seconds,board.board,board.hardware_id,board.software_id,board.shuttle_id);
    rails = 1;
    if (checked("reset shuttle rails", coines_set_shuttleboard_vdd_vddio_config(0, 0))) goto done;
    delay_us(100000, NULL);
    if (configure(&dev, &cfg, log) || stopped) goto done;
    csv = fopen("samples.csv", "wx");
    if (!csv) { perror("samples.csv"); goto done; }
    rc = capture(csv, log, &dev, &cfg, seconds);
done:
    if (csv && fclose(csv)) { perror("samples.csv"); rc=1; }
    if (rails && checked("power off shuttle", coines_set_shuttleboard_vdd_vddio_config(0, 0))) rc=1;
    if (checked("close USB",coines_close_comm_intf(COINES_COMM_INTF_USB, NULL))) rc=1;
    if (log) {
        fprintf(log,"complete=%d\n",rc==0);
        if (fclose(log)) { perror("session.txt"); rc=1; }
    }
    return rc;
}
