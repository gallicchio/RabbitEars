// re_rx.v - the receiver of one module: IF to baseband, then three correlators against the MSK code, half a chip early, prompt and late.
//
// The reference's phase is nco + the code's phase at the receiver's own code position. The position runs with the word count, starts at an offset that
// software sets, and slides by code_inc (a signed fraction of a word per word, 2^-32), so that a clock 100 ppm away is followed without software.
// Chip table: {quarter turns before this chip [1:0], sign} for each chip (sign 1 = +1).
`default_nettype none
// W is the number of samples a word here: the bits a word of the transceiver (20), or fewer from a slower sampler (4 on the ECP5 host).
module re_rx #(parameter W = 20, parameter WPC = 8, parameter NCHIP = 1000, parameter IFP = 4, parameter TABLE = "ddc.mem") (
    input  wire         clk, go,            // go: the sine tables may be read
    input  wire [W-1:0] rx,
    input  wire [4:0]   if_phase,
    input  wire [39:0]  count,              // the word count that goes with rx
    input  wire         on, first, last,    // from re_slots, for this word
    input  wire [3:0]   slot,
    input  wire [7:0]   piece,
    input  wire         ld_nco, ld_pos, ld_inc,       // pulses
    input  wire [31:0]  nco_inc_i, code_inc_i,
    input  wire [9:0]   pos_chip,           // the chip and the word in it that the prompt arm is to stand at when the code itself stands at 0
    input  wire [2:0]   pos_sub,
    input  wire         code_zero,          // the transmit code's word 0
    input  wire         cfg_clk, we_chip,
    input  wire [15:0]  waddr,
    input  wire [2:0]   wdata,
    output reg          rec_valid = 1'b0,
    output reg  [383:0] rec = 384'd0
);
    localparam D = WPC / 2;                 // half a chip
    localparam [9:0] STEP = 256 / WPC, HALF = 128 / WPC;

    wire signed [9:0] bi, bq;
    re_ddc #(.W(W), .IFP(IFP), .TABLE(TABLE)) u_ddc (.clk(clk), .rx(rx), .phase(if_phase), .i(bi), .q(bq));

    // ---- carrier
    reg [31:0] nco = 32'd0, nco_inc = 32'd0;
    always @(posedge clk) begin
        if (ld_nco) nco_inc <= nco_inc_i;
        nco <= nco + nco_inc;
    end

    // ---- the receiver's place in the code
    (* ram_style = "distributed" *) reg [2:0] chips [0:1023];
    integer n;
    initial for (n = 0; n < 1024; n = n + 1) chips[n] = 3'd0;
    always @(posedge cfg_clk) if (we_chip) chips[waddr[9:0]] <= wdata;
    reg  [9:0]  chip = 10'd0;
    reg  [2:0]  sub = 3'd0;
    reg  [31:0] frac = 32'd0, code_inc = 32'd0;
    reg         arm_pos = 1'b0;
    wire [32:0] fsum = {1'b0, frac} + {1'b0, code_inc};
    // code_inc is signed: a carry without a borrow means one word more, a borrow one word less
    wire        more = !code_inc[31] &&  fsum[32];
    wire        less =  code_inc[31] && !fsum[32];
    wire [9:0]  chip1 = (chip == NCHIP - 1) ? 10'd0 : chip + 10'd1;
    always @(posedge clk) begin
        if (ld_pos) arm_pos <= 1'b1;
        if (ld_inc) code_inc <= code_inc_i;
        frac <= fsum[31:0];
        if (arm_pos && code_zero) begin
            chip <= pos_chip; sub <= pos_sub; arm_pos <= ld_pos; frac <= 32'h8000_0000;
        end else if (more) begin
            if (sub >= WPC - 2) begin sub <= sub - (WPC - 2); chip <= chip1; end else sub <= sub + 3'd2;
        end else if (!less) begin
            if (sub == WPC - 1) begin sub <= 3'd0; chip <= chip1; end else sub <= sub + 3'd1;
        end
    end
    reg [2:0] cd = 3'd0, sd = 3'd0;
    reg [9:0] code_ph = 10'd0;
    wire [9:0] ramp = sd * STEP + HALF;
    always @(posedge clk) begin
        cd <= chips[chip]; sd <= sub;
        code_ph <= {cd[2:1], 8'd0} + (cd[0] ? ramp : -ramp);
    end

    // ---- line up: the sample leaves re_ddc 4 clocks after rx. early is D words ahead of prompt, late D behind
    reg [9:0]  hist [0:2*D];
    reg [9:0]  phe = 0, php = 0, phl = 0;
    reg [31:0] nco_d [0:1];
    integer k, k0, k1, k2;                  // a counter for each block: Yosys will not have one that two blocks set
    initial begin for (k0 = 0; k0 <= 2*D; k0 = k0 + 1) hist[k0] = 10'd0; nco_d[0] = 0; nco_d[1] = 0; end
    always @(posedge clk) begin
        hist[0] <= code_ph;
        for (k = 1; k <= 2*D; k = k + 1) hist[k] <= hist[k-1];
        nco_d[0] <= nco; nco_d[1] <= nco_d[0];
        phe <= hist[0]   + nco_d[1][31:22];
        php <= hist[D]   + nco_d[1][31:22];
        phl <= hist[2*D] + nco_d[1][31:22];
    end
    reg [2:0]  ctl [0:3];
    reg [31:0] nco_at [0:0];
    initial begin for (k2 = 0; k2 < 4; k2 = k2 + 1) ctl[k2] = 3'd0; nco_at[0] = 32'd0; end
    always @(posedge clk) begin
        ctl[0] <= {on, first, last};
        for (k1 = 1; k1 < 4; k1 = k1 + 1) ctl[k1] <= ctl[k1-1];
        nco_at[0] <= nco_d[1];               // the phase that goes with phe, php, phl now
    end

    wire signed [31:0] ei, eq, pi, pq, li, lq;
    wire de, dp, dl;
    re_arm u_e (.clk(clk), .go(go), .i(bi), .q(bq), .ph(phe), .on(ctl[3][2]), .first(ctl[3][1]), .last(ctl[3][0]), .sum_i(ei), .sum_q(eq), .done(de));
    re_arm u_p (.clk(clk), .go(go), .i(bi), .q(bq), .ph(php), .on(ctl[3][2]), .first(ctl[3][1]), .last(ctl[3][0]), .sum_i(pi), .sum_q(pq), .done(dp));
    re_arm u_l (.clk(clk), .go(go), .i(bi), .q(bq), .ph(phl), .on(ctl[3][2]), .first(ctl[3][1]), .last(ctl[3][0]), .sum_i(li), .sum_q(lq), .done(dl));

    // ---- the record: where the piece began, the carrier's phase there, how many words, how many ones
    reg [39:0] c_first = 40'd0, c_hold = 40'd0;
    reg [31:0] n_first = 32'd0, n_hold = 32'd0;
    reg [31:0] pos_first = 32'd0, pos_hold = 32'd0;     // chip, word in it, fraction: where the early arm stood at the piece's first word
    reg [15:0] words = 16'd0, w_hold = 16'd0;
    reg [19:0] ones = 20'd0, o_hold = 20'd0;
    reg [3:0]  s_hold = 4'd0;
    reg [7:0]  p_hold = 8'd0;
    reg [5:0]  pc = 6'd0;
    reg        on_d = 1'b0, first_d = 1'b0, last_d = 1'b0;
    reg [3:0]  slot_d = 4'd0;
    reg [7:0]  piece_d = 8'd0;
    integer b;
    reg [5:0]  s;
    always @(posedge clk) begin
        s = 6'd0;
        for (b = 0; b < W; b = b + 1) s = s + rx[b];
        pc <= s; on_d <= on; first_d <= on & first; last_d <= on & last; slot_d <= slot; piece_d <= piece;
        if (on && first) begin c_first <= count; pos_first <= {chip, sub, frac[31:13]}; end
        if (on_d) begin
            words <= first_d ? 16'd1 : words + 16'd1;
            ones  <= first_d ? pc : ones + pc;
        end
        if (ctl[3][2] && ctl[3][1]) n_first <= nco_at[0];
        if (last_d) begin c_hold <= c_first; w_hold <= words + 16'd1; o_hold <= ones + pc; s_hold <= slot_d; p_hold <= piece_d; pos_hold <= pos_first; end
        if (ctl[3][2] && ctl[3][0]) n_hold <= n_first;
        rec_valid <= dp;
        if (dp) rec <= {32'd0, lq, li, eq, ei, pq, pi, {12'd0, o_hold}, pos_hold, n_hold, c_hold[31:0], {s_hold, p_hold[3:0], c_hold[39:32], w_hold}};
    end
endmodule
`default_nettype wire
