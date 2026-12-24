// re_arm.v - one correlator: turns the complex samples back by the reference's phase (1024 steps a turn) and adds them up over a piece.
// ph, on, first and last belong to the sample now at i, q. sum_* are valid with done.
`default_nettype none
module re_arm (
    input  wire               clk,
    input  wire signed [9:0]  i, q,
    input  wire [9:0]         ph,
    input  wire               on, first, last,
    output reg  signed [31:0] sum_i = 32'sd0,
    output reg  signed [31:0] sum_q = 32'sd0,
    output reg                done = 1'b0
);
    (* rom_style = "block" *) reg [17:0] rom [0:1023];     // {sin, cos}, 9 bits each
    initial $readmemh("sincos.mem", rom);
    reg [17:0] r0 = 0, r1 = 0;
    reg signed [9:0] i0 = 0, i1 = 0, q0 = 0, q1 = 0;
    reg [2:0] c0 = 0, c1 = 0, c2 = 0, c3 = 0;
    reg signed [18:0] ic = 0, qs = 0, qc = 0, is = 0;
    reg signed [19:0] re = 0, im = 0;
    reg signed [33:0] ai = 0, aq = 0;
    wire signed [8:0] co = r1[8:0], si = r1[17:9];
    always @(posedge clk) begin
        r0 <= rom[ph]; i0 <= i; q0 <= q; c0 <= {on, first, last};
        r1 <= r0;      i1 <= i0; q1 <= q0; c1 <= c0;
        ic <= i1 * co; qs <= q1 * si; qc <= q1 * co; is <= i1 * si; c2 <= c1;
        re <= ic + qs; im <= qc - is; c3 <= c2;
        if (c3[2]) begin
            ai <= c3[1] ? re : ai + re;
            aq <= c3[1] ? im : aq + im;
        end
    end
    reg l4 = 1'b0;
    always @(posedge clk) begin
        l4 <= c3[2] & c3[0];
        done <= l4;
        if (l4) begin sum_i <= ai[33:2]; sum_q <= aq[33:2]; end
    end
endmodule
`default_nettype wire
