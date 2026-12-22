# Trident firmware

STM32CubeIDE project for the REV_A distribution board (STM32C011F4P6). It switches the three
Bitaxe loads on and off one after another, so the 5 V rail doesn't sag.

## Behaviour

| State | Loads | Button LED |
|---|---|---|
| `BOOT` | off, 3 s after power-on | off |
| `OFF` | all off | on 1 s every 5 s |
| `RAMP_UP` | one more on every 3 s: 1, 2, 3 | flashes every 1 s |
| `ON` | all on | steady on |
| `RAMP_DOWN` | one more off every 3 s: 3, 2, 1 | flashes every 0.5 s |

- A press counts once the button is held for 0.1 s (`BTN_HOLD_MS`). It starts `RAMP_UP` from
  `OFF`, `RAMP_DOWN` from `ON`, and turns a running ramp around.
- Two load changes are always at least 3 s apart, also when a ramp is turned around. A ramp
  started from `OFF` or `ON` switches its first load right away (the last change was long ago).
- A button held at power-up has to be released first.
- The watchdog (IWDG, 4 s) resets the board if the loop hangs. All loads are off again after any reset.

## Log

USART1 TX on PC14 (J6 pin 6, the SWO position on the programming header), 115200 8N1, TX only:

```
[0000 000003.0] ALWAYS BOOT   https://github.com/kiu/trident REV A
[0000 000003.0] ALWAYS BOOT   build fw-20261128-1751 b829dfb-dirty (dev build)
[0000 000003.0] ALWAYS BOOT   reset POWER, uid 0036003A3436510E30333731
[0000 000003.0] ALWAYS BOOT   clock 12 MHz
[0000 000003.0] INFO   STATE  Switched state from BOOT to OFF
[0000 000008.5] INFO   ACTION Button pressed
[0000 000008.5] INFO   STATE  Switched state from OFF to RAMP_UP
[0000 000008.5] INFO   POWER  Load 1 turned on (1/3)
```

Format from STM32-common (`SPEC.md` sections 1 and 2): uptime as days plus hhmmss.t (doesn't
wrap), level, category, text. The greeting (the `BOOT` lines) comes after the 3 s boot wait. The
reset cause lists every RCC flag that is set: an internal reset also pulls NRST, so a watchdog
reset reads `PIN+IWDG`. The hash gets `-dirty` when `firmware/` has uncommitted changes.

PC side: `py -3 tools/serial_log.py` writes every line with the PC time to `logs/serial.log`
(git-ignored). Settings for the USB-serial adapter (VID/PID, `dtr = off` with auto-reset) go into
`tools.ini` `[serial]`; the options are in STM32-common's `tools.example.ini`.

## Layout

- `trident/trident.ioc`: CubeMX configuration. HSI 12 MHz, button PA2 (pull-up, low = pressed),
  LED PA3, loads 1–3 on PA6/PA5/PA4 (RL01–RL03_TRIG), USART1 TX on PC14, IWDG.
- `trident/Core/Src/trident.c`, `trident.h`: our code. Generated files are only
  changed inside `USER CODE` blocks.
- `trident/Core/*/common/`, `tools/`: copied from STM32-common (log, greeting; `git_version.py`,
  `release.py`, `bin2uf2.py`, `serial_log.py`), version and commit in each file's first line.
  Change them there, not here; `stm32common.py check` compares them. Settings in
  `Core/Inc/stm32common_config.h`.
- `tools/git_version.py`: pre-build step (Debug and Release). Writes the build name, git hash and
  release flag to `Core/Inc/build_info.h`, which is git-ignored. Needs `py` and `git` in PATH.

## Build

STM32CubeIDE: `Release` = `-O2 -g3`. Or headless:

```
stm32cubeidec --launcher.suppressErrors -nosplash -application org.eclipse.cdt.managedbuilder.core.headlessbuild -data <workspace> -import <path>\firmware\trident -cleanBuild trident/Release
```

Size (2026-11-28): 11.5 KB flash of 16 KB, 2.2 KB RAM of 6 KB.

Release: `py -3 tools/release.py -m "..."` (plan), then `--apply` / `--commit`; see its help.

## Flash (SWD, ST-Link)

```
STM32_Programmer_CLI -c port=SWD mode=UR -w trident/Release/trident.elf -v -rst
```
