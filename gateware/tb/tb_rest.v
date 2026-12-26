// tb_rest.v - the word count, the code, the oscillator and the IF phase begin together again after the word clock was bad, whatever a cut clock did to them; and nothing may be sent meanwhile.
// And they stay together when the count turns over, 73 minutes after the start: the counters are put just before that by hand.
// Each counter is put wrong by hand while clk_bad is high, which begins and ends at any moment. The check: afterwards all follow from the count.   iverilog, see gateware/README.md
`timescale 1ns/1ps
module tb;
    reg cfg = 0, clk = 0, bad = 0; always #4 cfg = ~cfg; always #2 clk = ~clk;
    wire [1:0] dis; integer k, wrong = 0, early = 0, turned = 0, seed = 5; reg [39:0] c, was;
    re_core #(.W(20), .WPC(8), .IFP(4), .CODE_AW(13), .CAP_AW(13), .TABLE("ddc.mem")) d (.cfg_clk(cfg), .cfg_rstn(1'b1),
        .s_axi_awaddr(16'd0), .s_axi_awvalid(1'b0), .s_axi_wdata(32'd0), .s_axi_wvalid(1'b0), .s_axi_bready(1'b1), .s_axi_araddr(16'd0), .s_axi_arvalid(1'b0), .s_axi_rready(1'b1),
        .scl(2'b11), .sda(2'b11), .tx_fault(2'b00), .los(2'b00), .mod_abs(2'b00), .gt_status(16'd0), .gt_ok(2'b11), .clk(clk), .clk_bad(bad), .stamp(1'b0), .rxdata(40'd0), .tx_dis(dis));
    task check; begin
        @(negedge clk) c = d.count;
        if (d.code_idx != c % 8000 || d.lo_idx != c[0] || d.if_phase != c % 4) wrong = wrong + 1;
    end endtask
    initial begin
        #100; check;
        for (k = 0; k < 300; k = k + 1) begin
            #($urandom(seed) % 300 + 0.001 * ($urandom(seed) % 1000)) bad = 1;
            #(1 + $urandom(seed) % 50);
            d.code_idx = $urandom(seed) % 8000; d.lo_idx = $urandom(seed); d.if_phase = $urandom(seed) % 4; d.count = $urandom(seed);
            #(0.001 * ($urandom(seed) % 9000)) if (dis != 2'b11) early = early + 1;
            bad = 0;
            #40 check; #($urandom(seed) % 200) check;
        end
        $display("%s 300 cuts of the word clock: %0d of 601 checks wrong, TX_DISABLE low in %0d", (wrong || early) ? "FAIL" : "ok  ", wrong, early);
        wrong = 0; @(negedge clk) was = 40'd1099511624000 - 20;
        d.count = was; d.code_idx = was % 8000; d.lo_idx = was[0]; d.if_phase = was % 4;
        for (k = 0; k < 9000; k = k + 1) begin
            check;
            if (c == 0) turned = turned + 1;
            if (c != ((was == 40'd1099511623999) ? 40'd0 : was + 40'd1)) wrong = wrong + 1;
            was = c;
        end
        $display("%s the count turned over %0d time, %0d of 18000 checks wrong", (wrong || turned != 1) ? "FAIL" : "ok  ", turned, wrong); $finish;
    end
endmodule
