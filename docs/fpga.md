# FPGA module

`fpga` uses one canonical distribution: official Ubuntu packages. This avoids a
second conflicting OSS CAD Suite and a large external archive without committed
official checksum metadata. Required tools are Yosys, iCE40/ECP5 nextpnr,
Icarus Verilog, Verilator, GTKWave, and GHDL. Generic nextpnr and
openFPGALoader are optional.

The stack directly supports iCE40 and ECP5 place-and-route. Gowin/Apicula and
Xilinx 7-series support are not claimed by this package set; those workflows
need separately audited tools. Provisioning and verification do not enumerate
hardware, touch JTAG, change USB rules, program flash, or execute bitstreams.
Repository Verilog/VHDL fixtures support headless compile, lint, analysis, and
synthesis; GTKWave is never launched by tests.
