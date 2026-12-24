// re_ddc.v - one-bit samples at the line rate times the intermediate frequency's cosine and sine, summed over each word: a complex sample a word.
// The IF has a whole number of cycles in IFP words. TABLE holds, for word 0..IFP-1 and bit 0..W-1, {-sin, cos} as two 5-bit numbers (sw/patterns.py makes it).
// Latency 4: out belongs to the word that came in four clocks before.
`default_nettype none
module re_ddc #(parameter W = 20, parameter IFP = 4, parameter TABLE = "ddc.mem") (
    input  wire              clk,
    input  wire [W-1:0]      rx,            // bit 0 came first
    input  wire [4:0]        phase,         // 0..IFP-1
    output reg  signed [9:0] i = 10'sd0,
    output reg  signed [9:0] q = 10'sd0
);
    reg [9:0] rom [0:IFP*W-1];
    initial $readmemh(TABLE, rom);
    reg signed [5:0] ti [0:W-1];
    reg signed [5:0] tq [0:W-1];
    reg signed [7:0] ai [0:4];
    reg signed [7:0] aq [0:4];
    reg signed [9:0] bi0 = 0, bi1 = 0, bq0 = 0, bq1 = 0;
    integer k, n;
    reg signed [4:0] co, si;
    initial begin for (n = 0; n < W; n = n + 1) begin ti[n] = 0; tq[n] = 0; end for (n = 0; n < 5; n = n + 1) begin ai[n] = 0; aq[n] = 0; end end
    always @(posedge clk) begin
        for (k = 0; k < W; k = k + 1) begin
            co = rom[phase * W + k][4:0];
            si = rom[phase * W + k][9:5];
            ti[k] <= rx[k] ? co : -co;
            tq[k] <= rx[k] ? si : -si;
        end
        for (n = 0; n < 5; n = n + 1) begin
            ai[n] <= ti[4*n] + ti[4*n+1] + ti[4*n+2] + ti[4*n+3];
            aq[n] <= tq[4*n] + tq[4*n+1] + tq[4*n+2] + tq[4*n+3];
        end
        bi0 <= ai[0] + ai[1] + ai[2]; bi1 <= ai[3] + ai[4];
        bq0 <= aq[0] + aq[1] + aq[2]; bq1 <= aq[3] + aq[4];
        i <= bi0 + bi1; q <= bq0 + bq1;
    end
endmodule
`default_nettype wire
