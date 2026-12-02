# Sublustris Versio firmware (standard libDaisy app, internal flash, SPEC §5.3;
# seeded from Resilio Versio's firmware, its ADR 0011).
#
# Three variants, one main.cpp, selected by MODE (SPEC §7 M0/M3):
#   make -C firmware MODE=m0test   -> build/sublustris_versio_m0test.bin  (SPEC §7 M0)
#   make -C firmware MODE=profile  -> build/sublustris_versio_profile.bin (SPEC §7 M3)
#   make -C firmware [MODE=release]-> build/sublustris_versio.bin         (default; the real instrument)
#
# `make -C firmware all-variants` builds all three and reports each size
# against the 128 KB internal-flash limit (SPEC §5.3), failing if any is over.
#
# PROFILE_BLOCK (profile variant only, default 48, SPEC §5) selects the audio
# block size so M3 can compare 48 vs 96/128:
#   make -C firmware MODE=profile PROFILE_BLOCK=96

MODE ?= release
PROFILE_BLOCK ?= 48
# Profile-only switches (overnight review, 26 Oct 2026; firmware/README.md "profile"):
#   PROFILE_FZ=0          the profile build without flush-to-zero (FPSCR/FPDSCR.FZ)
#   PROFILE_SDRAM_TIGHT=0 the corner lap at libDaisy's SDRAM timing (the micro-tests still try 3 / 3)
#   PROFILE_ITCM=0        the profile with the Core's hot code in flash, as before ITCM (round 12)
# A non-default value gets its own object directory and .bin name (sublustris_versio_profile-nofz.bin, ...).
# Release and profile run Engine.o, Fdn.o and Plate.o from ITCM (STM32H750IB_flash_itcm.lds; M3 round 12,
# 26 Oct 2026: it boots, 2.5-3.5 points off every corner); m0test doesn't link the Core.
PROFILE_FZ ?= 1
PROFILE_SDRAM_TIGHT ?= 1
PROFILE_ITCM ?= 1
# Release-only switch (diagnostic, 26 Oct 2026): RELEASE_SDRAM_TIGHT=0 keeps libDaisy's SDRAM timing
# (sublustris_versio-sdlibdaisy.bin), to tell a timing fault on rack power from a CPU overrun.
RELEASE_SDRAM_TIGHT ?= 1
# RELEASE_DIAG=1: the playing build on USB power, knobs held at noon, its own test input, a serial report
# (sublustris_versio-diag.bin; main.cpp "RELEASE_DIAG").
RELEASE_DIAG ?= 0
# RELEASE_LATE_LIGHT=1: the rightmost LED flashes red after a late block, amber after a near one
# (sublustris_versio-latelight.bin; a diagnostic, not in the normal build: flash).
RELEASE_LATE_LIGHT ?= 0
# Integration dry run (trial switches, all off by default; each gets its own .bin name):
#   SIZE_GROUPS=n SIZE's crossfade in n groups (1, 2 or 8) as the default instead of 4 (Fdn.h IV_SIZE_GROUPS; -gn)
#   CANDIDATE=1   profile only: the candidate lap (main.cpp IV_PROFILE_CANDIDATE) in place of the corner lap,
#                 the micro-tests and the size_moves hunt (-candidate)
#   SIZESPIKE=1   profile only: the SIZE-spike lap (main.cpp IV_PROFILE_SIZESPIKE; 27 Oct 2026, the owner's red light on
#                 SIZE moves with an empty tank) in place of the corner lap (-sizespike)
#   SIZESPIKE=2   the same machinery, its A / B lap: each SIZE move as v1.0.48 ran its crossfade, then on the faster
#                 crossfade paths (prof::xfFast; the same output to the bit) (-sizespikeab)
#   CTL_O3=1      v1.0.51's control-rate flash trims undone (core/dsp/SizeOpt.h IV_CTL_OPT; -ctlo3)
#   SIZESPIKE=4   the CPU-save lap (28 Oct 2026): the CPU hunt's overloads (SHIMMER, WEAR 0.5, MOTION left), WEAR and
#                 MOTION apart, SIZE still, SPACE flips at WEAR 0.5 / MOTION left; SPLIT adds flip and tkabs (-cpusave)
#   SIZESPIKE=5   the audit lap (review 2 audit, 28 Oct 2026): unfreeze after SIZE moved while frozen, paint, every knob
#                 moving, WEAR's grit; a HASH line at boot (CRC-32 of a fixed render: equal across two builds = the same
#                 output on the module) and the stack's high-water mark on each DONE line (-audit)
#   SIZESPIKE=3   the CPU-hunt lap (28 Oct 2026, v1.0.52's notes): SIZE moves with ONSET at SHIMMER against BLOOM,
#                 and SPACE flips timed block by block around the flip (-cpuhunt)
#   (ABSORB_EXP=1 and SHIMMER_POLY=1, review2/cpu's trials of 28 Oct 2026, are built into every build since v1.0.81:
#                 the loss filters on std::exp, the shimmer window as a polynomial. A trial gets its own object
#                 directory and .bin name through TRIAL_TAG: overriding TRIAL_DEFS on the command line reused
#                 obj-release-48's objects, since make doesn't track flags.)
#   LEAN=1        (the default since 29 Oct 2026) Engine::process without loop unswitching and Fdn::runBlock without
#                 loop splitting (core/dsp/SizeOpt.h IV_LEAN_LOOPS), HAL_I2C_Slave_Transmit wrapped to a stub, sqrtf as
#                 one vsqrt, LedPwm's initialisers dropped (review 2 audit: -2,144 B, the same output: the audit lap's
#                 HASH matched on the module, 0x3b18a2ac both ways, and its timing within 0.4 points).
#                 LEAN=0 builds without them (-nolean).
#   AUDIO_DIRECT=1 (the default since 30 Oct 2026; release only) the SAI's DMA straight to main.cpp's callback,
#                 not through libDaisy's AudioHandle (main.cpp IV_AUDIO_DIRECT; review 2 audit: -3,240 B, the same
#                 samples; the owner's rack check of v1.0.59 with it was clean, 30 Oct 2026).
#                 AUDIO_DIRECT=0 builds release through libDaisy's AudioHandle (-libaudio).
#   SDRAM_REFRESH=1 (the default since v1.0.63, 2 Nov 2026; release only) the SDRAM refreshed at the datasheet's rate
#                 (8192 rows in 64 ms: FMC_SDRTR COUNT 761), not libDaisy's (COUNT 2054, 168 ms a pass); main.cpp
#                 IV_SDRAM_REFRESH (review2/neutral, 29 Oct 2026; the same samples, +16 B). The SIZESPIKE=5 lap's
#                 REFRESH line times it. SDRAM_REFRESH=0 builds release at libDaisy's rate (-norefresh).
#   COLD_DIFFUSE=1 the cold test build (docs/research/diffuse-2026-12-02.md "Firmware test build"; release and profile): WEAR's
#                 knob is DIFFUSE, WEAR's chain (tape, breath, grain, hiss, crackle) and the Neve compiled out (core/dsp/SizeOpt.h
#                 IV_COLD_DIFFUSE; -cold: sublustris_versio-cold.bin, sublustris_versio_profile-cold.bin). Not a release.
#                 -mfp16-format=ieee: its echo line holds half floats (core/dsp/HalfLine.h; VCVTB, no library code).
#   DEPTH_IDEA=3 (with COLD_DIFFUSE=1; a measure, not a firmware to flash): ADR 0066's BLOOM idea (D, the swell holds the
#                 melt) compiled in on top of the cold build's echoes first (B, built in since proto/diffusio-fw2), to count
#                 its bytes (-d3; core/dsp/Engine.cpp IV_DEPTH_IDEA_FW; docs/research/diffusio-depth-2026-12-03.md).
SIZE_GROUPS ?=
COLD_DIFFUSE ?=
DEPTH_IDEA ?=
LEAN ?= 1
AUDIO_DIRECT ?= 1
SDRAM_REFRESH ?= 1
CTL_O3 ?=
CANDIDATE ?=
SIZESPIKE ?=
TRIAL_TAG = $(if $(filter 1,$(COLD_DIFFUSE)),-cold$(if $(DEPTH_IDEA),-d$(DEPTH_IDEA)))$(if $(SIZE_GROUPS),-g$(SIZE_GROUPS))$(if $(CTL_O3),-ctlo3)$(if $(filter 1,$(LEAN)),,-nolean)$(if $(filter 0,$(HAL_OS)),-nohalos)
TRIAL_DEFS =$(if $(filter 1,$(COLD_DIFFUSE)), -DIV_COLD_DIFFUSE=1 -mfp16-format=ieee$(if $(DEPTH_IDEA), -DIV_DEPTH_IDEA_FW=$(DEPTH_IDEA)))$(if $(SIZE_GROUPS), -DIV_SIZE_GROUPS=$(SIZE_GROUPS))$(if $(CTL_O3), -DIV_CTL_O3)$(if $(filter 1,$(LEAN)), -DIV_LEAN_LOOPS)$(if $(CANDIDATE), -DIV_PROFILE_CANDIDATE=1)$(if $(SIZESPIKE), -DIV_PROFILE_SIZESPIKE=$(SIZESPIKE))
# AUDIO_DIRECT and SDRAM_REFRESH are release only, so their tags and defines live with release's (not TRIAL_*:
# all-variants names the profile .bin from the release-mode make, and m0test / profile keep libDaisy's AudioHandle
# and refresh; the audit lap times both refresh rates itself).
RELEASE_TAG = $(if $(filter 0,$(RELEASE_SDRAM_TIGHT)),-sdlibdaisy)$(if $(filter 1,$(RELEASE_DIAG)),-diag)$(if $(filter 1,$(RELEASE_LATE_LIGHT)),-latelight)$(if $(filter 1,$(AUDIO_DIRECT)),,-libaudio)$(if $(filter 1,$(SDRAM_REFRESH)),,-norefresh)$(TRIAL_TAG)
PROFILE_TAG = $(if $(filter 0,$(PROFILE_FZ)),-nofz)$(if $(filter 0,$(PROFILE_SDRAM_TIGHT)),-sdlibdaisy)$(if $(filter 0,$(PROFILE_ITCM)),-noitcm)$(TRIAL_TAG)$(if $(CANDIDATE),-candidate)$(if $(SIZESPIKE),$(if $(filter 5,$(SIZESPIKE)),-audit,$(if $(filter 4,$(SIZESPIKE)),-cpusave,$(if $(filter 3,$(SIZESPIKE)),-cpuhunt,-sizespike$(if $(filter 2,$(SIZESPIKE)),ab)))))

ifeq ($(MODE),m0test)
  TARGET    = sublustris_versio_m0test
  MODE_DEFS = -DIV_MODE_M0TEST
else ifeq ($(MODE),profile)
  TARGET    = sublustris_versio_profile$(PROFILE_TAG)
  MODE_DEFS = -DIV_MODE_PROFILE -DIV_PROFILE_HOOKS -DIV_PROFILE_FZ=$(PROFILE_FZ) \
              -DIV_PROFILE_SDRAM_TIGHT=$(PROFILE_SDRAM_TIGHT) -DIV_ITCM=$(PROFILE_ITCM)
  # The boot BUILD line's short sha (main.cpp; profile only, so release's bytes don't move). -dirty: firmware/ or core/
  # differ from HEAD. make doesn't track flags: delete firmware/build before a build that's handed over.
  IV_SHA := $(shell git rev-parse --short=7 HEAD 2>/dev/null)$(shell git diff --quiet HEAD -- . ../core 2>/dev/null || echo -dirty)
  MODE_DEFS += -DIV_BUILD_SHA=\"$(IV_SHA)\"
  ifeq ($(PROFILE_ITCM),1)
    LDSCRIPT = STM32H750IB_flash_itcm.lds
  endif
else ifeq ($(MODE),release)
  TARGET    = sublustris_versio$(RELEASE_TAG)
  MODE_DEFS = -DIV_MODE_RELEASE -DIV_ITCM=1 -DIV_RELEASE_SDRAM_TIGHT=$(RELEASE_SDRAM_TIGHT) \
              -DIV_RELEASE_DIAG=$(RELEASE_DIAG) $(if $(filter 1,$(RELEASE_DIAG)),-DIV_PROFILE_HOOKS) \
              -DIV_LATE_LIGHT=$(RELEASE_LATE_LIGHT) $(if $(filter 1,$(AUDIO_DIRECT)),-DIV_AUDIO_DIRECT=1) \
              $(if $(filter 1,$(SDRAM_REFRESH)),-DIV_SDRAM_REFRESH=1)
  LDSCRIPT  = STM32H750IB_flash_itcm.lds
else
  $(error Unknown MODE '$(MODE)': use m0test, profile, or release)
endif

# m0test is a plain passthrough and doesn't link the Core.
# no_uart_spi.cpp stubs out libDaisy's UART/SPI DMA bookkeeping so the linker
# never pulls in uart.o/spi.o and the HAL code behind them (~15 KB, none of
# it used by this app in any variant; see that file for why it's safe).
#
# Profile: the Core's objects link FIRST. Inline functions defined in headers (Swell::processBlock,
# TapeOut::process, RadioStage::process / set, Swell::control, ...) are emitted in every object that
# calls them, and the linker keeps the first copy it meets. The profile's micro-tests call them from
# main.o, which is -Os, so with main.o first the Engine ran main.o's -Os copies (Swell::processBlock
# 596 B against release's 1,658 B, TapeOut::process 248 against 1,766, RadioStage::process 1,286
# against 2,516): the profile measured slower code than release ships (found in the overnight
# review, 26 Oct 2026; round 10's tape and radio numbers had it). Release keeps its order (and so its
# layout and size); its main.o calls none of them.
ifeq ($(MODE),m0test)
  CPP_SOURCES = main.cpp no_uart_spi.cpp
else ifeq ($(MODE),profile)
  CPP_SOURCES = $(wildcard ../core/dsp/*.cpp) main.cpp no_uart_spi.cpp
else
  CPP_SOURCES = main.cpp no_uart_spi.cpp $(wildcard ../core/dsp/*.cpp)
endif
C_INCLUDES += -I../core
C_DEFS     += $(MODE_DEFS) -DIV_PROFILE_BLOCK=$(PROFILE_BLOCK)$(TRIAL_DEFS)
# Firmware build: core/dsp/SizeOpt.h's IV_SIZE_OPT (-Os on control-rate code)
# and the shipped-voicings-only switch key off this.
C_DEFS     += -DIV_FIXED_VOICINGS
# The Core never allocates on the module: delay memory is attached (SPEC §5.2).
C_DEFS     += -DIV_NO_HEAP
# core/params/ParamSpec.h: the one table without the keys, labels and choices the module never reads (-432 B).
C_DEFS     += -DIV_PARAM_NO_TEXT
# No fused multiply-add (Resilio M3, 29 Sep 2026; its ADR 0030). On the M7, GCC's vfma accumulates
# into its destination, so every a*b+c becomes vmov/vfma/vmov and each one
# waits for the last: ~9 cycles per multiply-add, even for independent ones
# (Resilio's M3 bench). A separate vmul + vadd is three-operand and
# pipelines. Rounding differs from the desktop build in the last bit only.
C_DEFS     += -ffp-contract=off
C_DEFS     += -DIV_FIRMWARE_D2 # core/dsp/SizeOpt.h IV_D2_BSS: the prime sieve in D2 SRAM (.d2_bss)
CPP_STANDARD = -std=gnu++17
OPT = -O3

# Object files are isolated per (MODE, PROFILE_BLOCK): all three variants
# compile the same main.cpp under different -D flags, so sharing one object
# directory would let a stale main.o from a previous MODE get silently
# relinked (same filename, unrelated content) into the "wrong" variant. Each
# combination gets its own scratch dir under build/, and the final artifacts
# are copied up to build/<TARGET>.* (flat) once linked, so the three .bin
# files always sit side by side under distinct, unambiguous names.
override BUILD_DIR = build/obj-$(MODE)-$(PROFILE_BLOCK)$(if $(filter profile,$(MODE)),$(PROFILE_TAG))$(if $(filter release,$(MODE)),$(RELEASE_TAG))
# libDaisy's own $(BUILD_DIR) rule is a plain `mkdir $@`, which fails for a
# nested path when build/ doesn't exist yet; pre-create it here (mkdir -p).
$(shell mkdir -p $(BUILD_DIR))

LIBDAISY_DIR = ../libs/libDaisy
# HAL_OS=1 (the flash hunt, Nov 2026): STM32 HAL's set-up files built here for size, ahead of libdaisy.a (whose -O3 copies then
# stay out of the link). -Os + libDaisy's own defines. No audio runs in them: boot, clocks, GPIO, ADC / SAI / I2C / TIM set-up, DMA set-up
# and the DMA interrupt (once per audio block; no per-sample code). Not m0test.
HAL_OS ?= 1
ifneq ($(MODE),m0test)
ifeq ($(HAL_OS),1)
HAL_OS_NAMES = stm32h7xx_hal stm32h7xx_hal_adc stm32h7xx_hal_adc_ex stm32h7xx_hal_cortex stm32h7xx_hal_gpio stm32h7xx_hal_i2c stm32h7xx_hal_i2c_ex \
               stm32h7xx_hal_rcc stm32h7xx_hal_rcc_ex stm32h7xx_hal_sai stm32h7xx_hal_sai_ex stm32h7xx_hal_sdram stm32h7xx_hal_tim stm32h7xx_hal_tim_ex \
               stm32h7xx_ll_fmc stm32h7xx_hal_dma
C_SOURCES += $(addprefix $(LIBDAISY_DIR)/Drivers/STM32H7xx_HAL_Driver/Src/,$(addsuffix .c,$(HAL_OS_NAMES)))
HAL_OS_OBJS = $(addprefix $(BUILD_DIR)/,$(addsuffix .o,$(HAL_OS_NAMES)))
$(HAL_OS_OBJS): OPT = -Os
$(HAL_OS_OBJS): C_DEFS += -Dflash_layout -DDATA_IN_D2_SRAM -DNDEBUG=1 -DRELEASE=1
endif
endif
SYSTEM_FILES_DIR = $(LIBDAISY_DIR)/core
include $(SYSTEM_FILES_DIR)/Makefile

# Size-optimise only our non-DSP, control-rate code (main.cpp: knob/switch/LED
# handling, boot pattern, serial logging in profile). DSP objects
# (core/dsp/*.cpp) keep the global
# -O3 above so release and profile always measure the identical,
# maximally-optimised per-sample code path (CPU numbers from profile stay
# valid for release). Saves flash without touching per-sample DSP speed.
$(BUILD_DIR)/main.o: OPT = -Os

# LEAN=1 (review 2 audit): libDaisy's I2CHandle::TransmitBlocking links HAL_I2C_Slave_Transmit (638 B) for an I2C
# slave mode nothing here uses (the Seed 1.1 codec's set-up is a master); its one call goes to a stub
# (no_uart_spi.cpp __wrap_HAL_I2C_Slave_Transmit) and the HAL's copy is collected.
ifeq ($(LEAN),1)
ifneq ($(MODE),m0test)
LDFLAGS += -Wl,--wrap=HAL_I2C_Slave_Transmit
endif
endif

# Internal flash limit for NE Firmware Swap installs (SPEC §5.3).
FLASH_LIMIT = 131072

# libDaisy's included Makefile defines `all` (elf+hex+bin in $(BUILD_DIR));
# this appends the copy-up step so `make` alone (default goal = all) leaves
# a flat build/<TARGET>.bin/.elf/.hex behind.
all: copy-artifacts

.PHONY: copy-artifacts
copy-artifacts: $(BUILD_DIR)/$(TARGET).bin $(BUILD_DIR)/$(TARGET).hex
	@mkdir -p build
	@cp $(BUILD_DIR)/$(TARGET).elf build/$(TARGET).elf
	@cp $(BUILD_DIR)/$(TARGET).hex build/$(TARGET).hex
	@cp $(BUILD_DIR)/$(TARGET).bin build/$(TARGET).bin

.PHONY: size
size: build/$(TARGET).bin
	@bytes=$$(wc -c < build/$(TARGET).bin | tr -d ' '); \
	pct=$$((bytes * 100 / $(FLASH_LIMIT))); \
	echo "$(TARGET).bin: $$bytes / $(FLASH_LIMIT) bytes ($$pct%)"; \
	if [ $$bytes -gt $(FLASH_LIMIT) ]; then echo "ERROR: exceeds internal flash (SPEC §5.3)"; exit 1; fi; \
	if [ $$pct -ge 95 ]; then echo "WARNING: $(TARGET).bin is at $$pct% of the internal-flash limit (SPEC §5.3) - getting close"; fi

# Builds all three variants (release, m0test, profile) and reports each
# size against the 128 KB limit. Fails (nonzero exit) if any variant is
# over, and warns (without failing) once a variant is at 95% or more.
.PHONY: all-variants
all-variants:
	@$(MAKE) --no-print-directory MODE=release
	@$(MAKE) --no-print-directory MODE=m0test
	@$(MAKE) --no-print-directory MODE=profile
	@echo ""; \
	echo "=== Variant sizes vs $(FLASH_LIMIT)-byte internal-flash limit (SPEC §5.3) ==="; \
	fail=0; warn=0; \
	for f in sublustris_versio$(RELEASE_TAG) sublustris_versio_m0test sublustris_versio_profile$(PROFILE_TAG); do \
		bytes=$$(wc -c < build/$$f.bin | tr -d ' '); \
		pct=$$((bytes * 100 / $(FLASH_LIMIT))); \
		if [ $$bytes -gt $(FLASH_LIMIT) ]; then status="EXCEEDS LIMIT"; fail=1; \
		elif [ $$pct -ge 95 ]; then status="WARNING: >=95%"; warn=1; \
		else status="ok"; fi; \
		printf "  %-28s %7d / %d bytes (%3d%%)  %s\n" $$f.bin $$bytes $(FLASH_LIMIT) $$pct "$$status"; \
	done; \
	if [ $$warn -eq 1 ] && [ $$fail -eq 0 ]; then \
		echo ""; echo "WARNING: at least one variant is at 95% or more of the internal-flash limit (SPEC §5.3)."; \
	fi; \
	exit $$fail
