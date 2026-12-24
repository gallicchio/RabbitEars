`timescale 1ns/1ps
// Every pair of a 10-bit and a 9-bit factor through re_mul, against a plain product two clocks later. Once as Vivado and the simulators read it:
//   iverilog -g2012 -s tb -o /tmp/m gateware/tb/tb_mul.v gateware/rtl/re_mul.v && vvp -n /tmp/m
// and once as Yosys reads it, with -DYOSYS: then MULT18X18D is the model below (18 x 18 bits, a register on each factor, no other; from Lattice's description of
// the cell, no measurement). That checks the order of the bits and the signs, not the chip.
module tb;
    reg c = 0; always #4 c = ~c;
    reg signed [9:0] a = 0, a1 = 0; reg signed [8:0] b = 0, b1 = 0; reg signed [18:0] want = 0; wire signed [18:0] p;
    re_mul #(.AW(10), .BW(9)) d (.clk(c), .a(a), .b(b), .p(p));
    integer n = 0, bad = 0, seen = 0;
    always @(posedge c) begin
        {a, b} <= n; a1 <= a; b1 <= b; want <= a1 * b1; n <= n + 1;
        if (n > 4) begin seen = seen + 1; if (p !== want) bad = bad + 1; end
        if (n == (1 << 19) + 8) begin
            $display("%s: %0d products, %0d wrong", bad ? "FAILED" : "ok", seen, bad);
            $finish;
        end
    end
endmodule
`ifdef YOSYS
module MULT18X18D #(parameter REG_INPUTA_CLK = "NONE", REG_INPUTA_CE = "CE0", REG_INPUTA_RST = "RST0", REG_INPUTB_CLK = "NONE", REG_INPUTB_CE = "CE0", REG_INPUTB_RST = "RST0",
        REG_INPUTC_CLK = "NONE", REG_PIPELINE_CLK = "NONE", REG_OUTPUT_CLK = "NONE", GSR = "ENABLED") (
    input wire CLK0, CE0, RST0, SIGNEDA, SIGNEDB, SOURCEA, SOURCEB,
    input wire A17, A16, A15, A14, A13, A12, A11, A10, A9, A8, A7, A6, A5, A4, A3, A2, A1, A0, B17, B16, B15, B14, B13, B12, B11, B10, B9, B8, B7, B6, B5, B4, B3, B2, B1, B0,
    output wire P35, P34, P33, P32, P31, P30, P29, P28, P27, P26, P25, P24, P23, P22, P21, P20, P19, P18, P17, P16, P15, P14, P13, P12, P11, P10, P9, P8, P7, P6, P5, P4, P3, P2, P1, P0);
    wire [17:0] ai = {A17, A16, A15, A14, A13, A12, A11, A10, A9, A8, A7, A6, A5, A4, A3, A2, A1, A0}, bi = {B17, B16, B15, B14, B13, B12, B11, B10, B9, B8, B7, B6, B5, B4, B3, B2, B1, B0};
    reg [17:0] ar = 0, br = 0;
    always @(posedge CLK0) if (RST0) begin ar <= 0; br <= 0; end else if (CE0) begin ar <= ai; br <= bi; end
    wire [17:0] x = (REG_INPUTA_CLK == "CLK0") ? ar : ai, y = (REG_INPUTB_CLK == "CLK0") ? br : bi;
    wire signed [35:0] xs = {{18{SIGNEDA & x[17]}}, x}, ys = {{18{SIGNEDB & y[17]}}, y};
    assign {P35, P34, P33, P32, P31, P30, P29, P28, P27, P26, P25, P24, P23, P22, P21, P20, P19, P18, P17, P16, P15, P14, P13, P12, P11, P10, P9, P8, P7, P6, P5, P4, P3, P2, P1, P0} = xs * ys;
    initial if (REG_PIPELINE_CLK != "NONE" || REG_OUTPUT_CLK != "NONE") $display("FAILED: a register that the model has not");
endmodule
`endif
