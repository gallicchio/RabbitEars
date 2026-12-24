// tb_board.v - a board's whole top with the vendor's own model of its transceivers, the processor stood in for. Lane 0's transmitter feeds lane 1's receiver and the
// other way round, DELAY later. Asked: does everything come out of reset with the clock recovery held on the reference; does TX_DISABLE stay high all the while;
// are the bits in the order that our patterns assume; does the sampling point stand still?
`timescale 1ps/1ps
`default_nettype none
`ifndef DELAY
`define DELAY 3170
`endif
module tb_board;
    reg  clkin = 0;
    wire [1:0] txp, txn;
    reg  [1:0] rxp = 0, rxn = 3;
    always @(txp or txn) begin rxp <= #(`DELAY) {txp[0], txp[1]}; rxn <= #(`DELAY) {txn[0], txn[1]}; end
    wire [1:0] dis;
    wire [7:0] led;
`ifdef ZCU102
    localparam W = 20, N = 8000, UI = 200;
    reg  osc = 0;
    always #4000 osc = ~osc;
    always #3200 clkin = ~clkin;
    wire [3:0] en;
    zcu102_top #(.POR(8)) dut (.clk125_p(osc), .clk125_n(~osc), .gtrefclk_p(clkin), .gtrefclk_n(~clkin), .gth_rxp(rxp), .gth_rxn(rxn), .gth_txp(txp), .gth_txn(txn), .sfp_enable(en), .led(led));
    assign dis = {~en[2], ~en[0]};
`else
    localparam W = 20, N = 4000, UI = 400;
    always #4000 clkin = ~clkin;
    wire [1:0] rs; tri1 [1:0] scl, sda;
    brain1_top dut (.refclk0_p(clkin), .refclk0_n(~clkin), .refclk1_p(1'b0), .refclk1_n(1'b1), .gtp_rxp(rxp), .gtp_rxn(rxn), .gtp_txp(txp), .gtp_txn(txn),
        .sfp_tx_disable(dis), .sfp_rate_select(rs), .sfp_tx_fault(2'b00), .sfp_los(2'b00), .sfp_mod_abs(2'b00), .sfp_scl(scl), .sfp_sda(sda), .led(led));
`endif
    reg [W-1:0] code [0:N-1];
    integer k, j, bad, best, at, tries, lane, errors = 0;
    reg [31:0] d;
    reg [W*60-1:0] rx;
    reg [W*N-1:0] tx;
    integer now, late, first [0:1];
    // TX_DISABLE must not fall unasked
    reg asked = 0;
    always @(dis) if ($time > 0 && !asked && dis !== 2'b11) begin errors = errors + 1; $display("FAIL  TX_DISABLE is %b at %0d ps, nobody asked", dis, $time); end

    initial begin
        $readmemh("code.mem", code);
        for (k = 0; k < N; k = k + 1) tx[W*k +: W] = code[k];          // bit 0 of word 0 is the first in time
        #1100000;
        dut.u_ps.rd(16'h0, d); $display("ID %h", d);
        for (tries = 0; tries < 400 && d[7:0] !== 8'hFF; tries = tries + 1) begin #1000000; d = {30'd0, dut.ok}; if (&d[1:0]) d = 32'hFF; if (tries % 20 == 19) $display("      %0d us, ready %b", $time / 1000000, dut.ok); end
        dut.u_ps.rd(16'hC, d);
        $display("%s  transceivers ready after %0d us, status %h", &dut.ok ? "ok  " : "FAIL", $time / 1000000, d);
        if (!(&dut.ok)) begin errors = errors + 1; $finish; end
        // the pattern straight into the players' memories (writing it over the bus is tested in the big simulator)
        $readmemh("code.mem", dut.u_core.g_lane[0].g_on.u_lane.u_play.code);
        $readmemh("code.mem", dut.u_core.g_lane[1].g_on.u_lane.u_play.code);
        for (lane = 0; lane < 2; lane = lane + 1) dut.u_ps.wr(16'h100 * (lane + 1), 32'h11);     // play the code whatever the slots say, not asking to send
        #3000000;
        for (tries = 0; tries < 4; tries = tries + 1) for (lane = 0; lane < 2; lane = lane + 1) begin
            for (k = 0; k < 60; k = k + 1) begin @(posedge dut.clk) #1 rx[W*k +: W] = lane ? dut.rxdata[2*W-1:W] : dut.rxdata[W-1:0]; end
            now = dut.u_core.code_idx;
            // 1100 bits: where in the pattern do they fit, and how well?
            best = 9999; at = -1;
            for (j = 0; j < W * (N - 60); j = j + 1) begin
                if (rx[0 +: 64] == tx[j +: 64] || (best == 9999 && $countones(rx[0 +: 64] ^ tx[j +: 64]) < 8)) begin
                    bad = $countones(rx[0 +: 1100] ^ tx[j +: 1100]);
                    if (bad < best) begin best = bad; at = j; end
                end
            end
            late = ((now - 60) * W - at + 2 * N * W) % (N * W);            // bits from the player's word to the receiver's
            if (tries == 0) first[lane] = late;
            $display("%s  lane %0d receives the other's pattern: %0d of 1100 bits wrong, %0d bits (%0d ps) after it was played", best < 3 && late == first[lane] ? "ok  " : "FAIL", lane, best, late, late * UI);
            if (best >= 3 || late != first[lane]) errors = errors + 1;
            #4000000;
        end
        $display("%s  TX_DISABLE %b, led %b", dis === 2'b11 ? "ok  " : "FAIL", dis, led);
        $display("%0d errors, %0d us", errors, $time / 1000000);
        $finish;
    end
    initial begin #(64'd3000000000); $display("FAIL  gave up at 3 ms"); $finish; end
endmodule
`default_nettype wire
