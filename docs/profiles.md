# Profiles

`make profile PROFILE=<name>` applies one profile.

The complete playbook installs every profile except SDR. Databases are supplied
only as temporary Docker Compose services. The embedded profile covers Arduino,
ESP32, AVR, ARM, OpenOCD and serial tools. STK500 support is provided through
AVRDUDE.
