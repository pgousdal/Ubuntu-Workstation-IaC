# Verilog counter fixture

MIT-licensed. Compile with `iverilog -o counter_tb counter.v counter_tb.v`, lint
with `verilator --lint-only counter.v`, or synthesize with `yosys -p 'read_verilog counter.v; synth'`.
