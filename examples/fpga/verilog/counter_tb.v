// SPDX-License-Identifier: MIT
module counter_tb;
  reg clk = 0; reg reset = 1; wire [3:0] count;
  counter dut(.clk(clk), .reset(reset), .count(count));
  always #1 clk = ~clk;
  initial begin #3 reset = 0; #20 $finish; end
endmodule
