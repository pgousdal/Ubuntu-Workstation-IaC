# Embedded development

The `embedded` profile (`make profile PROFILE=embedded`) installs the native
toolchain from the Ubuntu archive and provides opt-in external tools for
microcontroller development.

## Included (required, from the archive)

| Tool | Purpose |
| --- | --- |
| `avrdude` | AVR/STK500 ISP programmer driver (usbasp, avrisp, etc.) |
| `gcc-avr` / `avr-libc` | AVR GCC toolchain and C library |
| `gcc-arm-none-eabi` | ARM Cortex-M bare-metal toolchain |
| `gdb-multiarch` | Multi-arch debugger (ARM debugging) |
| `openocd` | Open On-Chip Debugger (ST-LINK, J-Link, CMSIS-DAP) |
| `dfu-util` | DFU firmware flashing |
| `picocom` / `minicom` | Serial terminal emulators |

These are installed through `roles/apt_mgmt` and **fail loudly** if any is
unavailable on the current Ubuntu release.

## Arduino CLI (opt-in)

`arduino-cli` is not in the Ubuntu archive. It is installed as a **pinned**
binary from the official GitHub release (`get_url`, no piped install script)
only when enabled:

```yaml
install_arduino_cli: true      # default false
arduino_cli_version: "1.5.1"
arduino_cli_checksum: ""       # optional sha256 hex
```

After enabling, re-run the profile. The binary lands in `~/.local/bin/arduino-cli`.

## ESP32

ESP32 flashing is covered by `esptool` (installed as a uv tool in
`uv_tools`) and `platformio` (`pio`). Neither requires system packages.

## Serial device access (opt-in)

Common USB-serial adapters and dev boards ship under `dialout` group access
only when enabled:

```yaml
embedded_serial_udev: true     # default false
```

This:

1. adds the workstation user to the `dialout` group, and
2. installs `/etc/udev/rules.d/99-embedded-serial.rules` granting `dialout`
   read/write on CP210x, FTDI, CH340/CH341, Arduino, ST-LINK, J-Link and
   Teensy devices.

Enable it only for boards you actually use. After provisioning, log out and
back in so the group membership and udev rules take effect.

## Verification

- `openocd`, `avrdude`, and the ARM/AVR toolchain are covered by `make verify`
  and `make doctor` (required).
- `arduino-cli` is opt-in and not part of the default doctor gates.
