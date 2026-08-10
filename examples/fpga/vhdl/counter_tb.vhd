-- SPDX-License-Identifier: MIT
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity counter_tb is end;
architecture test of counter_tb is
  signal clk: std_logic := '0'; signal reset: std_logic := '1';
  signal count: unsigned(3 downto 0);
begin
  dut: entity work.counter port map(clk, reset, count);
  clk <= not clk after 1 ns;
  process begin wait for 3 ns; reset <= '0'; wait for 20 ns; assert false report "done" severity note; wait; end process;
end;
