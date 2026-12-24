# zcu102_impl.xdc - implementation only: the wizard's clocks do not exist before. Every crossing between the register clock and the word clock goes through
# rtl/cdc.v or is a register that software sets before use.
set_clock_groups -asynchronous -group [get_clocks clk125] -group [get_clocks gtrefclk] \
    -group [get_clocks -include_generated_clocks -of_objects [get_pins -of_objects [get_cells -hierarchical -filter {REF_NAME == GTHE4_CHANNEL}] -filter {REF_PIN_NAME == TXOUTCLK || REF_PIN_NAME == RXOUTCLK}]]
