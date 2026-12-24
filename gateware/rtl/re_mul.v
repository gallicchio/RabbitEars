// re_mul.v - a signed product, two clocks after its factors: a register on each factor, one on the product.
//
// On an ECP5 the factors' registers must be the multiplier's own. Yosys leaves those unused and takes flip-flops from the fabric, wherever the placer has
// room: in the full White Rabbit node one placement had them 57 columns away and 3 ns of wire on each side of the multiplier (114 MHz of the 125 wanted).
// So Yosys, which only the ECP5 host uses, gets the primitive by name; Vivado makes these small products of look-up tables and meets both hosts' clocks. gateware/tb/tb_mul.v tries both.
`default_nettype none
module re_mul #(parameter AW = 10, parameter BW = 9) (     // neither above 18
    input  wire                      clk,
    input  wire signed [AW-1:0]      a,
    input  wire signed [BW-1:0]      b,
    output reg  signed [AW+BW-1:0]   p = 0
);
`ifdef YOSYS
    wire signed [17:0] x = a, y = b;                        // sign-extended
    wire        [35:0] z;
    MULT18X18D #(.REG_INPUTA_CLK("CLK0"), .REG_INPUTA_CE("CE0"), .REG_INPUTA_RST("RST0"), .REG_INPUTB_CLK("CLK0"), .REG_INPUTB_CE("CE0"), .REG_INPUTB_RST("RST0"),
                 .REG_INPUTC_CLK("NONE"), .REG_PIPELINE_CLK("NONE"), .REG_OUTPUT_CLK("NONE"), .GSR("DISABLED")) m (
        .CLK0(clk), .CE0(1'b1), .RST0(1'b0), .SIGNEDA(1'b1), .SIGNEDB(1'b1), .SOURCEA(1'b0), .SOURCEB(1'b0),
        .A17(x[17]), .A16(x[16]), .A15(x[15]), .A14(x[14]), .A13(x[13]), .A12(x[12]), .A11(x[11]), .A10(x[10]), .A9(x[9]),
        .A8(x[8]), .A7(x[7]), .A6(x[6]), .A5(x[5]), .A4(x[4]), .A3(x[3]), .A2(x[2]), .A1(x[1]), .A0(x[0]),
        .B17(y[17]), .B16(y[16]), .B15(y[15]), .B14(y[14]), .B13(y[13]), .B12(y[12]), .B11(y[11]), .B10(y[10]), .B9(y[9]),
        .B8(y[8]), .B7(y[7]), .B6(y[6]), .B5(y[5]), .B4(y[4]), .B3(y[3]), .B2(y[2]), .B1(y[1]), .B0(y[0]),
        .P35(z[35]), .P34(z[34]), .P33(z[33]), .P32(z[32]), .P31(z[31]), .P30(z[30]), .P29(z[29]), .P28(z[28]), .P27(z[27]),
        .P26(z[26]), .P25(z[25]), .P24(z[24]), .P23(z[23]), .P22(z[22]), .P21(z[21]), .P20(z[20]), .P19(z[19]), .P18(z[18]),
        .P17(z[17]), .P16(z[16]), .P15(z[15]), .P14(z[14]), .P13(z[13]), .P12(z[12]), .P11(z[11]), .P10(z[10]), .P9(z[9]),
        .P8(z[8]), .P7(z[7]), .P6(z[6]), .P5(z[5]), .P4(z[4]), .P3(z[3]), .P2(z[2]), .P1(z[1]), .P0(z[0]));
    always @(posedge clk) p <= z[AW+BW-1:0];
`else
    reg signed [AW-1:0] x = 0;
    reg signed [BW-1:0] y = 0;
    always @(posedge clk) begin x <= a; y <= b; p <= x * y; end
`endif
endmodule
`default_nettype wire
