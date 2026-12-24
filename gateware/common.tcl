# common.tcl - the last part of both Vivado builds: run, check, report, copy. A build that misses its timing, or whose clocks are not what we think, leaves no bitstream.
proc rabbit_build {bdir project top out channel {bit 1}} {
    launch_runs synth_1 -jobs 4
    wait_on_run synth_1
    if {[get_property PROGRESS [get_runs synth_1]] != "100%"} { error "synthesis failed" }
    set_property STEPS.WRITE_BITSTREAM.ARGS.BIN_FILE true [get_runs impl_1]
    if {$bit} { launch_runs impl_1 -to_step write_bitstream -jobs 4 } else { launch_runs impl_1 -to_step route_design -jobs 4 }
    wait_on_run impl_1
    if {$bit && [get_property PROGRESS [get_runs impl_1]] != "100%"} { error "implementation failed" }
    open_run impl_1
    set wns [get_property SLACK [get_timing_paths -max_paths 1 -nworst 1 -setup]]
    set whs [get_property SLACK [get_timing_paths -max_paths 1 -nworst 1 -hold]]
    file mkdir [file dirname $out]
    report_timing_summary -file $out.timing.rpt
    report_utilization -hierarchical -file $out.use.rpt
    report_clock_interaction -file $out.clocks.rpt
    report_cdc -details -file $out.cdc.rpt
    report_methodology -file $out.methodology.rpt
    # every transceiver's four user clocks must come from one buffer: transmit and receive run on one word clock
    set from {}
    foreach c [get_cells -hierarchical -filter "REF_NAME == $channel"] {
        foreach p {TXUSRCLK TXUSRCLK2 RXUSRCLK RXUSRCLK2} {
            lappend from [get_pins -leaf -filter {DIRECTION == OUT} -of_objects [get_nets -segments -of_objects [get_pins $c/$p]]]
        }
        puts "BUILD $c at [get_property LOC $c]"
    }
    puts "BUILD user clocks from: [lsort -unique $from]"
    if {[llength [lsort -unique $from]] != 1} { error "the user clocks have more than one source" }
    puts "BUILD WNS $wns ns, WHS $whs ns"
    if {$wns < 0 || $whs < 0} { error "timing not met: nothing copied" }
    if {!$bit} { puts "BUILD routed, no bitstream"; return }
    foreach e {bit bin} { file copy -force $bdir/$project.runs/impl_1/$top.$e $out.$e }
    puts "BUILD wrote $out.bit"
}
