// tb_board.v - a board's whole top with the vendor's own model of its transceivers, the processor stood in for. Lane 0's transmitter feeds lane 1's receiver and the
// other way round, DELAY later. Asked: does everything come out of reset with the clock recovery held on the reference; does TX_DISABLE stay high all the while;
// are the bits in the order that our patterns assume; does the sampling point stand still?
// Of the ZCU102's two halves the one that HALF names is tested (0, the upper two cages, by itself); the other one's lanes are joined alike, and both must count alike.
`timescale 1ps/1ps
`default_nettype none
`ifndef TRIES
`define TRIES 400
`endif
`ifndef DELAY
`define DELAY 3170
`endif
`ifndef HALF
`define HALF 0
`endif
`define CH dut.u_gtp.inst.gtp_core_init_i.gtp_core_i.gt0_gtp_core_i.gtpe2_i
`define SEQ dut.u_gtp.inst.gtp_core_init_i.gtp_core_i.gt0_gtp_core_i.gtrxreset_seq_i
module tb_board;
    reg  clkin = 0;
    wire [1:0] txp, txn;
    reg  [1:0] rxp = 0, rxn = 3;
`ifdef ZCU102
`define CORE dut.g_half[`HALF].u_core
`define OK dut.g_half[`HALF].ok
`define GC dut.g_half[`HALF].gc
`define OFF (16'h8000 * `HALF)
`else
`define CORE dut.u_core
`define OK dut.ok
`define GC dut.gc
`define OFF 16'h0
    always @(txp or txn) begin rxp <= #(`DELAY) {txp[0], txp[1]}; rxn <= #(`DELAY) {txn[0], txn[1]}; end
`endif
    wire [1:0] dis;
    wire [7:0] led;
`ifdef ZCU102
    localparam W = 20, N = 8000, UI = 200;
    reg  osc = 0;
    always #4000 osc = ~osc;
    always #3200 clkin = ~clkin;
    wire [3:0] en, txp4, txn4;
    reg  [3:0] rxp4 = 0, rxn4 = 15;
    always @(txp4 or txn4) begin rxp4 <= #(`DELAY) {txp4[1:0], txp4[3:2]}; rxn4 <= #(`DELAY) {txn4[1:0], txn4[3:2]}; end       // SFP0 with SFP2, SFP1 with SFP3
    assign txp = {txp4[2 + `HALF], txp4[`HALF]};
    zcu102_top #(.POR(8)) dut (.clk125_p(osc), .clk125_n(~osc), .gtrefclk_p(clkin), .gtrefclk_n(~clkin), .gth_rxp(rxp4), .gth_rxn(rxn4), .gth_txp(txp4), .gth_txn(txn4), .sfp_enable(en), .led(led));
    assign dis = {~(en[2] | en[3]), ~(en[0] | en[1])};
    wire [2*W-1:0] rxd = {dut.rxdata[W*(2 + `HALF) +: W], dut.rxdata[W*`HALF +: W]};
`else
    localparam W = 20, N = 4000, UI = 400;
    always #4000 clkin = ~clkin;
    wire [1:0] rs; tri1 [1:0] scl, sda;
    wire [2*W-1:0] rxd = dut.rxdata;
    brain1_top dut (.refclk0_p(clkin), .refclk0_n(~clkin), .refclk1_p(1'b0), .refclk1_n(1'b1), .gtp_rxp(rxp), .gtp_rxn(rxn), .gtp_txp(txp), .gtp_txn(txn),
        .sfp_tx_disable(dis), .sfp_rate_select(rs), .sfp_tx_fault(2'b00), .sfp_los(2'b00), .sfp_mod_abs(2'b00), .sfp_scl(scl), .sfp_sda(sda), .led(led));
`endif
    reg [W-1:0] code [0:N-1];
    integer k, j, bad, best, at, tries, lane, errors = 0;
    reg [31:0] d;
    reg [W*60-1:0] rx;
    reg [W*220-1:0] seg;
    integer now, late, first [0:1];
    // TX_DISABLE must not fall unasked
    reg asked = 0;
    always @(dis) if ($time > 0 && !asked && dis !== 2'b11) begin errors = errors + 1; $display("FAIL  TX_DISABLE is %b at %0d ps, nobody asked", dis, $time); end

`ifndef ZCU102
    integer e_in = 0, e_us = 0, e_out = 0;
    always @(posedge `CH.GTPRXP) e_in = e_in + 1;
    always @(posedge `CH.RXUSRCLK) e_us = e_us + 1;
    always @(posedge `CH.RXOUTCLK) e_out = e_out + 1;
`endif
    task flags;
`ifdef ZCU102
        $display("      %0d us, ready %b", $time / 1000000, `OK);
`else
        $display("      %0d us, ready %b: PLL locked %b, sender done %b, receiver done %b, its steps %0d %0d, sender's %0d %0d, status %h", $time / 1000000, dut.ok, dut.lock, dut.tx_done, dut.rx_done,
            dut.u_gtp.inst.gtp_core_init_i.gt0_rxresetfsm_i.rx_state, dut.u_gtp.inst.gtp_core_init_i.gt1_rxresetfsm_i.rx_state,
            dut.u_gtp.inst.gtp_core_init_i.gt0_txresetfsm_i.tx_state, dut.u_gtp.inst.gtp_core_init_i.gt1_txresetfsm_i.tx_state, dut.gt_status);
        $display("            receiver 0's analog reset: step %0d, reset in %b out %b, analog part done %b, user ready %b", `SEQ.state, `SEQ.GTRXRESET_IN, `SEQ.GTRXRESET_OUT, `SEQ.RXPMARESETDONE,
            dut.u_gtp.inst.gtp_core_init_i.gtp_core_i.gt0_gtp_core_i.rxuserrdy_in);
        $display("            its pins: in %b%b (%0d edges), user clock %0d, clock out %0d, resets GT %b PMA %b LPM %b PCS %b buffer %b eye %b, ready %b, lock %b, idle %b, buffer %b, data %h", `CH.GTPRXP, `CH.GTPRXN, e_in, e_us, e_out,
            `CH.GTRXRESET, `CH.RXPMARESET, `CH.RXLPMRESET, `CH.RXPCSRESET, `CH.RXBUFRESET, `CH.EYESCANRESET, `CH.RXUSERRDY, `CH.RXCDRLOCK, `CH.RXELECIDLE, `CH.RXBUFSTATUS, `CH.RXDATA);
        $display("            what lane 1 sends: %h, player on %b, its control %h, output %b, swing %b, idle %b, inhibit %b, power %b, buffer %b", dut.txdata[2*W-1:W], dut.u_core.g_lane[1].g_on.u_lane.play, dut.u_core.g_lane[1].g_on.u_lane.r_ctrl,
            txp, `CH.TXDIFFCTRL, `CH.TXELECIDLE, `CH.TXINHIBIT, `CH.TXPD, `CH.TXBUFSTATUS);
`endif
    endtask

    initial begin
        $readmemh("code.mem", code);
        #1100000;
        dut.u_ps.rd(`OFF, d); $display("ID %h", d);
`ifdef EARLY
        for (lane = 0; lane < 2; lane = lane + 1) begin dut.u_ps.wr(`OFF + 16'h100 * (lane + 1), 32'h11); $display("      lane %0d plays 0101, %0d ns", lane, $time / 1000); end
`endif
`ifdef NOLPM
        force `GC[17] = 1'b0; force `GC[40] = 1'b0;
`endif
`ifdef NOHOLD
        force `GC[16] = 1'b0; force `GC[39] = 1'b0;
`endif
        for (tries = 0; tries < `TRIES && d[7:0] !== 8'hFF; tries = tries + 1) begin #1000000; d = {30'd0, `OK}; if (&d[1:0]) d = 32'hFF; if (tries % 5 == 4) flags; end
        dut.u_ps.rd(`OFF + 16'hC, d);
        $display("%s  transceivers ready after %0d us, status %h", &`OK ? "ok  " : "FAIL", $time / 1000000, d);
        if (!(&`OK)) begin errors = errors + 1; $finish; end
        // the pattern straight into the players' memories (writing it over the bus is tested in the big simulator)
        $readmemh("code.mem", `CORE.g_lane[0].g_on.u_lane.u_play.code);
        $readmemh("code.mem", `CORE.g_lane[1].g_on.u_lane.u_play.code);
        for (lane = 0; lane < 2; lane = lane + 1) begin dut.u_ps.wr(`OFF + 16'h100 * (lane + 1), 32'h01); $display("      lane %0d told to play", lane); end     // the player runs; nobody asks to send
        force `CORE.g_lane[0].g_on.u_lane.mode = 2'd3; force `CORE.g_lane[1].g_on.u_lane.mode = 2'd3;
        #3000000;
        for (tries = 0; tries < 4; tries = tries + 1) for (lane = 0; lane < 2; lane = lane + 1) begin
            for (k = 0; k < 60; k = k + 1) begin @(posedge dut.clk) #1 rx[W*k +: W] = lane ? rxd[2*W-1:W] : rxd[W-1:0]; end
            now = `CORE.code_idx;
            // 1100 bits: how much later than they were played, up to 160 words, do they fit, and how well?
            for (k = 0; k < 220; k = k + 1) seg[W*k +: W] = code[(now - 220 + k + 2 * N) % N];      // what was played in the last 220 words
            best = 9999; late = -1;
            for (j = 0; j < 160 * W; j = j + 1) begin bad = $countones(rx[0 +: 1100] ^ seg[160 * W - j +: 1100]); if (bad < best) begin best = bad; late = j; end end
            if (best >= 3) $display("      word %0d, received, first bit on the right: %h", now, rx[0 +: 240]);
            if (tries == 0) first[lane] = late;
            $display("%s  lane %0d receives the other's pattern: %0d of 1100 bits wrong, %0d bits (%0d ps) after it was played", best < 3 && late == first[lane] ? "ok  " : "FAIL", lane, best, late, late * UI);
            if (best >= 3 || late != first[lane]) errors = errors + 1;
            #4000000;
        end
`ifdef ZCU102
        for (k = 0; k < 20; k = k + 1) begin @(posedge dut.clk) #1 if (dut.g_half[0].u_core.count !== dut.g_half[1].u_core.count || dut.g_half[0].u_core.code_idx !== dut.g_half[1].u_core.code_idx) j = -1; end
        $display("%s  the two halves count alike: %0d and %0d", j < 0 ? "FAIL" : "ok  ", dut.g_half[0].u_core.count, dut.g_half[1].u_core.count);
        if (j < 0) errors = errors + 1;
`endif
        $display("%s  TX_DISABLE %b, led %b", dis === 2'b11 ? "ok  " : "FAIL", dis, led);
        $display("%0d errors, %0d us", errors, $time / 1000000);
        $finish;
    end
    always #2000000 $display("      . %0d us", $time / 1000000);
    initial begin #(64'd6000000000); $display("FAIL  gave up at 6 ms"); $finish; end
endmodule
`default_nettype wire
