# build.tcl - the ZCU102's bitstream from nothing. Vivado 2024.1:
#   vivado -mode batch -source gateware/zcu102/build.tcl -tclargs [build folder, default build/zcu102] [standin | lower]
# "lower": the same design on the two lower cages, SFP1 and SFP3, as rabbit_zcu102_lower, for a cable that joins them while the upper two serve other boards.
# The ZCU102's XCZU9EG needs a licence for Vivado's Enterprise edition, issued for the computer that runs this. With "standin" the same design goes through
# synthesis, placing and routing on an XCZU7EV of the same speed grade and with the same transceivers, which the free edition builds: a check of the wizard's
# settings, of the size and of the timing, no bitstream.
# Writes build/out/rabbit_zcu102.bit and .bin (fpgautil wants the .bin). The processor system comes from Jason's earlier, tested project for this board.
set here [file dirname [file normalize [info script]]]
set gw   [file dirname $here]
set root [file dirname $gw]
set bdir [expr {[llength $argv] > 0 ? [file normalize [lindex $argv 0]] : "$root/build/zcu102"}]
set standin [expr {[lindex $argv 1] eq "standin"}]
set lower [expr {[lindex $argv 1] eq "lower"}]
if {[lindex $argv 1] ni {"" standin lower}} { error "the second word is standin or lower" }
set part [expr {$standin ? "xczu7ev-ffvc1156-2-e" : "xczu9eg-ffvb1156-2-e"}]
set col  [expr {$standin ? "X0" : "X1"}]
set ch0  ${col}Y[expr {$lower ? 13 : 12}]
set ch1  ${col}Y[expr {$lower ? 15 : 14}]
set_param general.maxThreads 4
create_project rabbit_zcu102 $bdir -part $part -force
if {!$standin} { set_property board_part xilinx.com:zcu102:part0:3.4 [current_project] }

# ---- the processor: one AXI4-Lite port at 0x8000_0000, on the board's own 125 MHz
create_bd_design ps
set ps [create_bd_cell -type ip -vlnv xilinx.com:ip:zynq_ultra_ps_e ps]
if {!$standin} { apply_bd_automation -rule xilinx.com:bd_rule:zynq_ultra_ps_e -config {apply_board_preset "1"} $ps }
set_property -dict [list CONFIG.PSU__USE__M_AXI_GP0 0 CONFIG.PSU__USE__M_AXI_GP1 0 CONFIG.PSU__USE__M_AXI_GP2 1 CONFIG.PSU__MAXIGP2__DATA_WIDTH 32 \
    CONFIG.PSU__FPGA_PL0_ENABLE 1 CONFIG.PSU__CRL_APB__PL0_REF_CTRL__FREQMHZ 100] $ps
set rst [create_bd_cell -type ip -vlnv xilinx.com:ip:proc_sys_reset rst]
set ic  [create_bd_cell -type ip -vlnv xilinx.com:ip:axi_interconnect ic]
set_property CONFIG.NUM_MI 1 $ic
create_bd_port -dir I -type clk axi_clk
set_property CONFIG.FREQ_HZ 125000000 [get_bd_ports axi_clk]
create_bd_port -dir O -type rst aresetn
create_bd_intf_port -mode Master -vlnv xilinx.com:interface:aximm_rtl:1.0 M_AXI_REG
set_property -dict [list CONFIG.PROTOCOL AXI4LITE CONFIG.ADDR_WIDTH 32 CONFIG.DATA_WIDTH 32] [get_bd_intf_ports M_AXI_REG]
connect_bd_net [get_bd_ports axi_clk] [get_bd_pins ps/maxihpm0_lpd_aclk] [get_bd_pins rst/slowest_sync_clk] [get_bd_pins ic/ACLK] [get_bd_pins ic/S00_ACLK] [get_bd_pins ic/M00_ACLK]
connect_bd_net [get_bd_pins ps/pl_resetn0] [get_bd_pins rst/ext_reset_in]
connect_bd_net [get_bd_pins rst/interconnect_aresetn] [get_bd_pins ic/ARESETN]
connect_bd_net [get_bd_pins rst/peripheral_aresetn] [get_bd_ports aresetn] [get_bd_pins ic/S00_ARESETN] [get_bd_pins ic/M00_ARESETN]
connect_bd_intf_net [get_bd_intf_pins ps/M_AXI_HPM0_LPD] [get_bd_intf_pins ic/S00_AXI]
connect_bd_intf_net [get_bd_intf_pins ic/M00_AXI] [get_bd_intf_ports M_AXI_REG]
set_property CONFIG.ASSOCIATED_BUSIF M_AXI_REG [get_bd_ports axi_clk]
set_property CONFIG.ASSOCIATED_RESET aresetn [get_bd_ports axi_clk]
assign_bd_address -offset 0x80000000 -range 0x00010000 -target_address_space [get_bd_addr_spaces ps/Data] [get_bd_addr_segs M_AXI_REG/Reg]
validate_bd_design
save_bd_design
generate_target all [get_files ps.bd]
add_files -norecurse [make_wrapper -files [get_files ps.bd] -top]

# ---- the transceiver: 5.0 Gb/s raw, 20 bits, QPLL0 (an LC oscillator, quieter than the channel's own). The transmitters' elastic buffers are bypassed and the wizard's controller aligns
# both lanes' serializers to the one word clock [UG576]: with the buffers, lane 1 came out of each reset at another place, up to 12 bits off (measured 2026-12-25, bringup/)
create_ip -name gtwizard_ultrascale -vendor xilinx.com -library ip -module_name gth_core
set_property -dict [list \
    CONFIG.CHANNEL_ENABLE "$ch0 $ch1" CONFIG.TX_MASTER_CHANNEL $ch0 CONFIG.RX_MASTER_CHANNEL $ch0 \
    CONFIG.TX_LINE_RATE 5.0 CONFIG.RX_LINE_RATE 5.0 CONFIG.TX_PLL_TYPE QPLL0 CONFIG.RX_PLL_TYPE QPLL0 \
    CONFIG.TX_REFCLK_FREQUENCY 156.25 CONFIG.RX_REFCLK_FREQUENCY 156.25 \
    CONFIG.TX_REFCLK_SOURCE "$ch0 clk0 $ch1 clk0" CONFIG.RX_REFCLK_SOURCE "$ch0 clk0 $ch1 clk0" \
    CONFIG.TX_DATA_ENCODING RAW CONFIG.RX_DATA_DECODING RAW \
    CONFIG.TX_USER_DATA_WIDTH 20 CONFIG.TX_INT_DATA_WIDTH 20 CONFIG.RX_USER_DATA_WIDTH 20 CONFIG.RX_INT_DATA_WIDTH 20 \
    CONFIG.TX_BUFFER_MODE 0 CONFIG.LOCATE_TX_BUFFER_BYPASS_CONTROLLER CORE CONFIG.RX_BUFFER_MODE 1 CONFIG.RX_EQ_MODE LPM CONFIG.FREERUN_FREQUENCY 125 \
    CONFIG.LOCATE_TX_USER_CLOCKING CORE CONFIG.LOCATE_RX_USER_CLOCKING EXAMPLE_DESIGN CONFIG.RX_OUTCLK_SOURCE RXOUTCLKPMA \
    CONFIG.ENABLE_OPTIONAL_PORTS {loopback_in rxcdrhold_in rxcdrovrden_in rxlpmgchold_in rxlpmhfhold_in rxlpmlfhold_in rxlpmoshold_in rxpolarity_in txpolarity_in txdiffctrl_in txpostcursor_in txprecursor_in rxbufstatus_out qpll0lock_out} \
] [get_ips gth_core]
generate_target all [get_files gth_core.xci]

# ---- ours
add_files -norecurse [concat [glob $gw/rtl/*.v] $here/zcu102_top.v $gw/patterns/5/ddc.mem $gw/patterns/5/sincos.mem]
if {$standin} {                         ;# the clocks only; the pins are wherever this part has them
    set p V8                            ;# MGTREFCLK0P of quad 226 [Vivado's package pins]
    set f [open $bdir/standin.xdc w]
    puts $f "set_property PACKAGE_PIN $p \[get_ports gtrefclk_p\]\ncreate_clock -name clk125 -period 8.000 \[get_ports clk125_p\]\ncreate_clock -name gtrefclk -period 6.400 \[get_ports gtrefclk_p\]"
    puts $f "set_property IOSTANDARD LVDS_25 \[get_ports {clk125_p clk125_n}\]\nset_false_path -to \[get_ports {led\[*\] sfp_enable\[*\]}\]"
    close $f
    add_files -fileset constrs_1 -norecurse [list $bdir/standin.xdc $here/zcu102_impl.xdc]
} elseif {$lower} {                     ;# the same pins but for the eight of the two lanes [UG1182 table 3-30]
    set f [open $here/zcu102.xdc]; set x [read $f]; close $f
    foreach {p old new} {rxp[0] D2 C4 rxn[0] D1 C3 txp[0] E4 D6 txn[0] E3 D5 rxp[1] B2 A4 rxn[1] B1 A3 txp[1] B6 A8 txn[1] B5 A7} {
        set a "PACKAGE_PIN $old \[get_ports {gth_$p}\]"
        if {[string first $a $x] < 0} { error "zcu102.xdc has changed: no $a" }
        set x [string map [list $a "PACKAGE_PIN $new \[get_ports {gth_$p}\]"] $x]
    }
    set f [open $bdir/lower.xdc w]; puts $f $x; close $f
    add_files -fileset constrs_1 -norecurse [list $bdir/lower.xdc $here/zcu102_impl.xdc]
    set_property generic LOWER=1 [current_fileset]
} else { add_files -fileset constrs_1 -norecurse [list $here/zcu102.xdc $here/zcu102_impl.xdc] }
set_property used_in_synthesis false [get_files zcu102_impl.xdc]
set_property top zcu102_top [current_fileset]
update_compile_order -fileset sources_1
source $gw/common.tcl
rabbit_build $bdir rabbit_zcu102 zcu102_top $root/build/out/rabbit_zcu102[expr {$standin ? "_standin" : $lower ? "_lower" : ""}] GTHE4_CHANNEL [expr {!$standin}]
