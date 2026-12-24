// re_fifo.v - wide words in on one clock, 32 bits at a time out on another. Overflow drops the new word and is counted.
`default_nettype none
module re_fifo #(parameter N = 12, parameter AW = 9) (
    input  wire            wclk, wen,
    input  wire [32*N-1:0] wdata,
    input  wire            rclk, clear,
    input  wire            pop,            // move on to the next 32 bits
    output reg  [31:0]     rdata = 32'd0,
    output reg  [AW:0]     level = 0,      // whole words waiting
    output wire [15:0]     lost
);
    (* ram_style = "block" *) reg [32*N-1:0] mem [0:(1<<AW)-1];
    reg [AW:0] wp = 0, wg = 0, rp = 0, rg = 0;
    wire [AW:0] wg_s, rg_s;
    function [AW:0] bin(input [AW:0] g); integer k; begin bin[AW] = g[AW]; for (k = AW - 1; k >= 0; k = k - 1) bin[k] = bin[k+1] ^ g[k]; end endfunction
    cdc_sync #(.W(AW+1)) u_w (.clk(rclk), .d(wg), .q(wg_s));
    cdc_sync #(.W(AW+1)) u_r (.clk(wclk), .d(rg), .q(rg_s));
    reg [AW:0] rb = 0;
    reg [15:0] drop = 16'd0;
    wire [AW:0] used = wp - rb;             // in its own width: compared directly with a number, the difference would be taken in 32 bits and be "full" after a wrap
    wire full = used[AW];
    always @(posedge wclk) begin
        rb <= bin(rg_s);
        if (wen) begin
            if (full) drop <= drop + 16'd1;
            else begin mem[wp[AW-1:0]] <= wdata; wp <= wp + 1'b1; end
        end
        wg <= wp ^ (wp >> 1);
    end
    cdc_snapshot #(.W(16)) u_l (.src_clk(wclk), .src_d(drop), .dst_clk(rclk), .dst_q(lost));
    reg [3:0] sel = 4'd0;
    reg [32*N-1:0] q = 0;
    reg [AW:0] wb = 0;
    always @(posedge rclk) begin
        wb <= bin(wg_s);
        level <= wb - rp;
        rg <= rp ^ (rp >> 1);
        q <= mem[rp[AW-1:0]];
        rdata <= q[32*sel +: 32];
        if (clear) begin rp <= wb; sel <= 4'd0; end
        else if (pop && level != 0) begin
            if (sel == N - 1) begin sel <= 4'd0; rp <= rp + 1'b1; end else sel <= sel + 4'd1;
        end
    end
endmodule
`default_nettype wire
