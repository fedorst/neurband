# Linux x86-64 host. Bosch supplies the COINES USB library in its SDK.
SDK := https://raw.githubusercontent.com/boschsensortec/COINES_SDK/495ba7415d7e108c58e4d1eea51441f9c973e390/coines-api
API := https://raw.githubusercontent.com/boschsensortec/BMP5_SensorAPI/3bd7c260419e4d08d7fa28343f27e0e6dd276411
BUILD := build
HEADERS := $(addprefix $(BUILD)/,coines.h coines_common.h bmp5.h bmp5_defs.h)
LIB := $(BUILD)/libcoines_64.so
.PHONY: all
all: $(BUILD)/record

$(BUILD)/record: record.c $(HEADERS) $(BUILD)/bmp5.c $(LIB) vendor.sha256
	cd $(BUILD) && sha256sum --check ../vendor.sha256
	$(CC) -std=c11 -O2 -Wall -Wextra $(CFLAGS) -I$(BUILD) record.c $(BUILD)/bmp5.c -L$(BUILD) -Wl,-rpath,'$$ORIGIN' -lcoines_64 -lm -o $@

$(BUILD)/coines.h $(BUILD)/coines_common.h: | $(BUILD)
	curl -fsSL --retry 2 '$(SDK)/$(notdir $@)' -o $@.tmp && mv $@.tmp $@
$(BUILD)/bmp5%: | $(BUILD)
	curl -fsSL --retry 2 '$(API)/$(notdir $@)' -o $@.tmp && mv $@.tmp $@
$(LIB): | $(BUILD)
	curl -fsSL --retry 2 '$(SDK)/pc/python/coinespy/libcoines_64.so' -o $@.tmp && mv $@.tmp $@
$(BUILD):
	mkdir -p $@
