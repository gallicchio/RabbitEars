// tb_gate.v - no block RAM is read while the word clock misbehaves in a reset (re_core.v, GATE). A stand-in for the transceiver: 20 to 60 ns after a reset of the transmitters goes out its word clock
// turns into short pulses at any moment, clk_bad follows late, and both are well again some microseconds after the reset ends. Every edge of that wild clock must find the four reads of each lane off,
// for at least two edges before; a reset of the receivers alone must not stop them; a reset that is written and taken back at once must still go out.   iverilog, see gateware/README.md. -DOPEN: GATE = 0, must fail
`timescale 1ns/1ps
`ifndef GATED
`ifdef OPEN
`define GATED 0
`else
`define GATED 1
`endif
`endif
module tb;
    parameter N = 60;
    integer seed = 7; reg cfg = 0, clk = 0, bad = 0, wild = 0; always #4 cfg = ~cfg;
    always if (wild) begin #(0.1 + 0.001 * ($urandom(seed) % 3000)) clk = ~clk; end else #2 clk = ~clk;
    integer k, n, edges = 0, wrong = 0, since = 0, least = 1000, went = 0, lost = 0, slow = 0, idle = 0; time t0;
    reg [15:0] aw = 0; reg [31:0] w = 0; reg v = 0; wire awr, wr; wire [2:0] rst;
    re_core #(.W(20), .WPC(8), .IFP(4), .CODE_AW(13), .CAP_AW(13), .TABLE("ddc.mem"), .GATE(`GATED)) d (.cfg_clk(cfg), .cfg_rstn(1'b1),
        .s_axi_awaddr(aw), .s_axi_awvalid(v), .s_axi_awready(awr), .s_axi_wdata(w), .s_axi_wvalid(v), .s_axi_wready(wr), .s_axi_bready(1'b1), .s_axi_araddr(16'd0), .s_axi_arvalid(1'b0), .s_axi_rready(1'b1),
        .scl(2'b11), .sda(2'b11), .tx_fault(2'b00), .los(2'b00), .mod_abs(2'b00), .gt_reset(rst), .gt_status(16'd0), .gt_ok(2'b11), .clk(clk), .clk_bad(bad), .stamp(1'b0), .rxdata(40'd0));
    // the enables where they are used, both lanes
    wire [7:0] on = {d.g_lane[0].g_on.u_lane.u_play.go, d.g_lane[0].g_on.u_lane.u_rx.u_e.go, d.g_lane[0].g_on.u_lane.u_rx.u_p.go, d.g_lane[0].g_on.u_lane.u_rx.u_l.go,
                     d.g_lane[1].g_on.u_lane.u_play.go, d.g_lane[1].g_on.u_lane.u_rx.u_e.go, d.g_lane[1].g_on.u_lane.u_rx.u_p.go, d.g_lane[1].g_on.u_lane.u_rx.u_l.go};
    always @(posedge clk) begin
        if (wild) begin edges = edges + 1; if (on != 0) wrong = wrong + 1; end
        since = (on != 0) ? 0 : since + 1;
    end
    // the transceiver
    always @(posedge (rst[0] | rst[2])) begin
        went = went + 1; #(20 + $urandom(seed) % 40) if (since < least) least = since; wild = 1; #(100 + $urandom(seed) % 400) bad = 1;
        wait (!(rst[0] | rst[2])); #(2000 + $urandom(seed) % 3000) wild = 0; #(200 + $urandom(seed) % 200) bad = 0;
    end
    task put(input [2:0] x); begin
        @(posedge cfg) #1 aw = 16'h0008; w = x; v = 1; @(posedge cfg); while (!(awr && wr)) @(posedge cfg); #1 v = 0; repeat (3) @(posedge cfg);
    end endtask
    initial begin
        #12000 if (on != 8'hFF) idle = idle + 1;
        for (k = 0; k < N; k = k + 1) begin
            n = went; put(k % 3 == 2 ? 3'd4 : k % 3 == 1 ? 3'd1 : 3'd5);
            if (k % 2) #($urandom(seed) % 3000);                    // or taken back at once
            put(3'd0); #1500 if (went != n + 1) lost = lost + 1;
            wait (!wild && !bad); #400 wait (!wild && !bad); t0 = $time; #9500 if (on != 8'hFF) slow = slow + 1;
            #($urandom(seed) % 300);
            put(3'd2); repeat (40) @(posedge clk) if (on != 8'hFF || rst != 3'd2) idle = idle + 1;
            put(3'd0);
        end
        $display("%s %0d resets of the transmitters, %0d wild edges of the word clock: a memory read at %0d of them, the reads off for %0d edges before at least; %0d resets lost; reads not back in 10 us after %0d; stopped without need %0d times",
                 (wrong || lost || slow || idle || least < 2 || edges < 10000) ? "FAIL" : "ok  ", N, edges, wrong, least, lost, slow, idle);
        $finish;
    end
endmodule
