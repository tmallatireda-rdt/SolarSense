#!/usr/bin/env bash
# Manual flashing when the automatic reset does not work.
# Run it, then: hold BOOT, tap EN (RST), release BOOT. It waits until the board answers.
set -e
D="$(cd "$(dirname "$0")" && pwd)/solarsense_node/build/esp32.esp32.esp32"
PORT="${1:-/dev/ttyUSB0}"
echo ">>> Now: hold BOOT, press and release EN, then release BOOT  (Ctrl+C to quit)"
exec ~/.arduino15/packages/esp32/tools/esptool_py/5.3.1/esptool --chip esp32 -p "$PORT" -b 115200 \
  --before no-reset --after hard-reset --connect-attempts 0 \
  write-flash 0x0 "$D/solarsense_node.ino.merged.bin"
