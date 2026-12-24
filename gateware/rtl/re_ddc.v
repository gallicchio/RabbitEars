// re_ddc.v - one-bit samples times the intermediate frequency's cosine and sine, summed over each word: a complex sample a word.
// The IF has a whole number of cycles in IFP words (a power of two). Four samples at a time go through a table with six inputs, {place in the IF's period,
// the four samples}, so there is one look-up between registers and nothing to multiply. TABLE (sw/patterns.py makes it) holds, for each group of four, each
// word of the period and each value of the samples, {sum of -/+ sine, sum of +/- cosine} as two 8-bit numbers, 15 a sample at most.
// Latency 4: out belongs to the word that came in four clocks before.
`default_nettype none
module re_ddc #(parameter W = 20, parameter IFP = 4, parameter TABLE = "ddc.mem") (
    input  wire              clk,
    input  wire [W-1:0]      rx,            // bit 0 came first
    input  wire [4:0]        phase,         // 0..IFP-1
    output reg  signed [9:0] i = 10'sd0,
    output reg  signed [9:0] q = 10'sd0
);
    localparam G = W / 4, H = (G + 2) / 3;  // groups of four samples, then groups of three of those: 5 and 2 at W = 20, 1 and 1 at W = 4
    localparam PB = (IFP > 2) ? 2 : 1, PER = 16 * IFP;
`ifdef YOSYS
    (* ram_style = "logic" *)
`else
    (* rom_style = "distributed" *)
`endif
    reg [15:0] rom [0:G*PER-1];
    initial $readmemh(TABLE, rom);
    reg  [W-1:0]  r = {W{1'b0}};
    reg  [PB-1:0] p = {PB{1'b0}};
    always @(posedge clk) begin r <= rx; p <= phase[PB-1:0]; end

    wire [8*G-1:0] ai, aq;
    genvar g;
    generate for (g = 0; g < G; g = g + 1) begin : g_four
        reg [15:0] t = 16'd0;
        always @(posedge clk) t <= rom[g * PER + {p, r[4*g +: 4]}];
        assign ai[8*g +: 8] = t[7:0];
        assign aq[8*g +: 8] = t[15:8];
    end endgenerate

    reg signed [9:0] bi [0:H-1];
    reg signed [9:0] bq [0:H-1];
    integer n, m;
    reg signed [9:0] xi, xq;
    initial for (n = 0; n < H; n = n + 1) begin bi[n] = 10'sd0; bq[n] = 10'sd0; end
    always @(posedge clk) begin
        for (n = 0; n < H; n = n + 1) begin
            xi = 10'sd0; xq = 10'sd0;
            for (m = 3*n; m < 3*n + 3 && m < G; m = m + 1) begin xi = xi + $signed(ai[8*m +: 8]); xq = xq + $signed(aq[8*m +: 8]); end
            bi[n] <= xi; bq[n] <= xq;
        end
        xi = 10'sd0; xq = 10'sd0;
        for (n = 0; n < H; n = n + 1) begin xi = xi + bi[n]; xq = xq + bq[n]; end
        i <= xi; q <= xq;                   // at most 15 x W x 2/pi: 382 at W = 40, so ten bits hold it
    end
endmodule
`default_nettype wire
