# RF design module

`rf-design` means circuit/network engineering, not software-defined radio. It
depends on `electronics` for ngspice/KiCad and on `toolchains` for uv. scikit-rf
1.8.0 is installed into the dedicated user-owned environment
`~/.local/share/ubuntu-workstation-iac/rf-design`; system Python and arbitrary
project environments remain untouched. The repository example constructs a
deterministic two-port network without hardware, datasets, or network access.
OpenEMS/AppCSXCAD are not installed because no dependable common Ubuntu channel
was selected. No receiver, transmitter, decoder, or SDR driver stack is owned.
