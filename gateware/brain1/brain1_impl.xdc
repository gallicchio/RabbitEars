# brain1_impl.xdc - implementation only: the wizard's clocks do not exist before. Every crossing between the register clock and the word clock goes through
# rtl/cdc.v or is a register that software sets before use.
set_clock_groups -asynchronous -group [get_clocks clk_fpga_0] -group [get_clocks gtp_refclk] \
    -group [get_clocks -include_generated_clocks -of_objects [get_pins -hierarchical -filter {NAME =~ *gtpe2_i/TXOUTCLK || NAME =~ *gtpe2_i/RXOUTCLK}]]
