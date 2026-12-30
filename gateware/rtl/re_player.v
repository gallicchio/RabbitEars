// re_player.v - plays one of the three patterns, W bits a word. All three are tied to the word count and not to the slots, so their phase never jumps.
`default_nettype none
module re_player #(parameter W = 20, parameter CODE_AW = 13, parameter LO_AW = 9) (
    input  wire               clk, go,      // go: the code's memory may be read
    input  wire               en,           // low: a still line (H7)
    input  wire [1:0]         mode,         // 1 quiet, 2 local oscillator, 3 code
    input  wire [CODE_AW-1:0] code_idx,
    input  wire [LO_AW-1:0]   lo_idx,
    input  wire [W-1:0]       quiet_word,
    output reg  [W-1:0]       txdata = {W{1'b0}},
    input  wire               cfg_clk,
    input  wire               we_code, we_lo,
    input  wire [15:0]        waddr,
    input  wire [W-1:0]       wdata
);
    (* ram_style = "block" *) reg [W-1:0] code [0:(1<<CODE_AW)-1];
    (* ram_style = "distributed" *) reg [W-1:0] lo [0:(1<<LO_AW)-1];
    integer i;
    initial begin for (i = 0; i < (1<<CODE_AW); i = i + 1) code[i] = 0; for (i = 0; i < (1<<LO_AW); i = i + 1) lo[i] = 0; end
    always @(posedge cfg_clk) begin
        if (we_code) code[waddr[CODE_AW-1:0]] <= wdata;
        if (we_lo)   lo[waddr[LO_AW-1:0]] <= wdata;
    end
    reg [W-1:0] c1 = 0, c2 = 0, l1 = 0, l2 = 0;
    reg [1:0]   m1 = 2'd0, m2 = 2'd0;
    reg         e1 = 1'b0, e2 = 1'b0;
    always @(posedge clk) begin
        if (go) c1 <= code[code_idx];
        l1 <= lo[lo_idx]; m1 <= mode; e1 <= en;
        c2 <= c1;             l2 <= l1;         m2 <= m1;   e2 <= e1;
        txdata <= !e2 ? {W{1'b0}} : (m2 == 2'd3) ? c2 : (m2 == 2'd2) ? l2 : quiet_word;
    end
endmodule
`default_nettype wire
