# build.tcl - the Brain-1's bitstream from nothing. Vivado 2024.1:
#   vivado -mode batch -source gateware/brain1/build.tcl -tclargs [build folder, default build/brain1]
# Writes build/out/rabbit_brain1.bit. The processor system and the transceiver wizard's settings come from Jason's earlier, tested project for this board.
set here [file dirname [file normalize [info script]]]
set gw   [file dirname $here]
set root [file dirname $gw]
set bdir [expr {[llength $argv] > 0 ? [file normalize [lindex $argv 0]] : "$root/build/brain1"}]
set_param general.maxThreads 4
create_project rabbit_brain1 $bdir -part xc7z012sclg485-1 -force

# ---- the processor: a 125 MHz clock and one AXI4-Lite port at 0x43C0_0000
source $here/ps7_brain1.tcl
create_bd_design ps
set ps7 [create_bd_cell -type ip -vlnv xilinx.com:ip:processing_system7 ps7]
apply_ps7_brain1 $ps7
set_property -dict [list CONFIG.PCW_USE_M_AXI_GP0 1 CONFIG.PCW_USE_S_AXI_HP0 0 CONFIG.PCW_EN_CLK0_PORT 1 CONFIG.PCW_EN_RST0_PORT 1 \
    CONFIG.PCW_EN_CLK1_PORT 0 CONFIG.PCW_EN_CLK2_PORT 0 CONFIG.PCW_EN_CLK3_PORT 0 CONFIG.PCW_FPGA0_PERIPHERAL_FREQMHZ 125 CONFIG.PCW_I2C0_PERIPHERAL_ENABLE 0] $ps7
create_bd_intf_port -mode Master -vlnv xilinx.com:interface:ddrx_rtl:1.0 DDR
create_bd_intf_port -mode Master -vlnv xilinx.com:display_processing_system7:fixedio_rtl:1.0 FIXED_IO
connect_bd_intf_net [get_bd_intf_pins ps7/DDR]      [get_bd_intf_ports DDR]
connect_bd_intf_net [get_bd_intf_pins ps7/FIXED_IO] [get_bd_intf_ports FIXED_IO]
set rst [create_bd_cell -type ip -vlnv xilinx.com:ip:proc_sys_reset rst]
set ic  [create_bd_cell -type ip -vlnv xilinx.com:ip:axi_interconnect ic]
set_property CONFIG.NUM_MI 1 $ic
create_bd_port -dir O -type clk fclk
create_bd_port -dir O -type rst aresetn
create_bd_intf_port -mode Master -vlnv xilinx.com:interface:aximm_rtl:1.0 M_AXI_REG
set_property -dict [list CONFIG.PROTOCOL AXI4LITE CONFIG.ADDR_WIDTH 32 CONFIG.DATA_WIDTH 32] [get_bd_intf_ports M_AXI_REG]
connect_bd_net [get_bd_pins ps7/FCLK_CLK0] [get_bd_ports fclk] [get_bd_pins ps7/M_AXI_GP0_ACLK] [get_bd_pins rst/slowest_sync_clk] \
    [get_bd_pins ic/ACLK] [get_bd_pins ic/S00_ACLK] [get_bd_pins ic/M00_ACLK]
connect_bd_net [get_bd_pins ps7/FCLK_RESET0_N] [get_bd_pins rst/ext_reset_in]
connect_bd_net [get_bd_pins rst/interconnect_aresetn] [get_bd_pins ic/ARESETN]
connect_bd_net [get_bd_pins rst/peripheral_aresetn] [get_bd_ports aresetn] [get_bd_pins ic/S00_ARESETN] [get_bd_pins ic/M00_ARESETN]
connect_bd_intf_net [get_bd_intf_pins ps7/M_AXI_GP0] [get_bd_intf_pins ic/S00_AXI]
connect_bd_intf_net [get_bd_intf_pins ic/M00_AXI]    [get_bd_intf_ports M_AXI_REG]
set_property CONFIG.ASSOCIATED_BUSIF M_AXI_REG [get_bd_ports fclk]
set_property CONFIG.ASSOCIATED_RESET aresetn   [get_bd_ports fclk]
assign_bd_address -offset 0x43C00000 -range 0x00010000 -target_address_space [get_bd_addr_spaces ps7/Data] [get_bd_addr_segs M_AXI_REG/Reg]
validate_bd_design
save_bd_design
generate_target all [get_files ps.bd]
add_files -norecurse [make_wrapper -files [get_files ps.bd] -top]

# ---- the transceiver: 2.5 Gb/s raw, 20 bits, everything on lane 0's transmit clock, the hold of the clock recovery brought out. The transmitters' elastic buffers are bypassed and the wizard
# aligns each lane's serializer to that clock [UG482]: with the buffers, lane 1 came out of each reset anywhere in 20 bits (measured 2026-12-25, bringup/)
create_ip -name gtwizard -vendor xilinx.com -library ip -module_name gtp_core
set ip [get_ips gtp_core]
foreach {k v} {
    gt0_usesharedlogic 1
    identical_val_tx_line_rate 2.5  identical_val_rx_line_rate 2.5  identical_val_tx_reference_clock 125.000  identical_val_rx_reference_clock 125.000
    gt0_val true  gt1_val true  gt2_val false  gt3_val false
    gt0_val_tx_refclk REFCLK0_Q0  gt0_val_rx_refclk REFCLK0_Q0  gt1_val_tx_refclk REFCLK0_Q0  gt1_val_rx_refclk REFCLK0_Q0
    gt0_val_tx_data_width 20  gt0_val_rx_data_width 20  gt0_val_encoding None  gt0_val_decoding None  gt0_val_drp true  gt0_val_drp_clock 125
    gt0_val_rxusrclk TXOUTCLK  gt0_val_rxcomma_deten false  gt0_val_port_rxslide false
    gt0_val_port_loopback true  gt0_val_port_rxpolarity true  gt0_val_port_txpolarity true  gt0_val_port_rxcdrhold true
    gt0_val_txdiffctrl true  gt0_val_txpostcursor true  gt0_val_txprecursor true  gt0_val_port_rxpmareset true  gt0_val_port_rxbufstatus true  gt0_val_txbuf_en false
    gt0_val_rx_termination_voltage Programmable  gt0_val_rx_cm_trim 800
} { if {[catch {set_property CONFIG.$k $v $ip} err]} { error "the wizard refuses $k = $v\n$err" } }
generate_target all [get_files gtp_core.xci]
# The wizard gives lane 1 a clock buffer of its own. Both lanes run on one PLL, so lane 0's word clock serves lane 1 as well (its serializer is aligned to it, its
# receive buffer takes up the phase), and the core then has one clock. common.tcl checks it again in the routed design.
set f [glob $bdir/rabbit_brain1.gen/sources_1/ip/gtp_core/gtp_core_gt_usrclk_source.v]
set h [open $f r]; set v [read $h]; close $h
set n [regsub -all {(assign GT1_[TR]XUSRCLK2?_OUT\s*=\s*)gt1_txusrclk_i} $v {\1gt0_txusrclk_i} v]
if {$n != 4} { error "expected four user clocks of lane 1, found $n" }
set h [open $f w]; puts -nonewline $h $v; close $h

# The receiver's threshold. The wizard ties RXLPMOSINTNTRLEN low, a port that UG482 does not explain, and then each reset leaves the threshold somewhere else, up to 200 mV off: at 253 mV 11 of 48 looks
# read 48 to 52 % of ones, the others 5 to 95. High, all 48 read 50.0, whatever arrived during the reset, and uneven patterns are read truly down to 134 mV. Ten other offset inputs, one at a
# time, did nothing or silenced the receiver (measured on two boards, four lanes, 2026-12-30: bringup/).
set f [glob $bdir/rabbit_brain1.gen/sources_1/ip/gtp_core/gtp_core_gt.v]
set h [open $f r]; set v [read $h]; close $h
if {[regsub {(\.RXLPMOSINTNTRLEN\s*\()tied_to_ground_i} $v {\1tied_to_vcc_i} v] != 1} { error "RXLPMOSINTNTRLEN is not where it was" }
set h [open $f w]; puts -nonewline $h $v; close $h

# ---- ours
add_files -norecurse [concat [glob $gw/rtl/*.v] $here/brain1_top.v $gw/patterns/2.5/ddc.mem $gw/patterns/2.5/sincos.mem]
add_files -fileset constrs_1 -norecurse [list $here/brain1.xdc $here/brain1_impl.xdc]
set_property used_in_synthesis false [get_files brain1_impl.xdc]
set_property top brain1_top [current_fileset]
update_compile_order -fileset sources_1
source $gw/common.tcl
rabbit_build $bdir rabbit_brain1 brain1_top $root/build/out/rabbit_brain1 GTPE2_CHANNEL
