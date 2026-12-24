// re_capture.v - keeps the raw received words of one stretch, from the first word of the next receive window (or at once), for the search in software.
`default_nettype none
module re_capture #(parameter W = 20, parameter AW = 13) (
    input  wire          clk,
    input  wire          arm, now,          // pulses: wait for the window's first word, or start now
    input  wire          start,             // the window's first word is on d
    input  wire [W-1:0]  d,
    input  wire [39:0]   count,
    output reg           busy = 1'b0,
    output reg           done = 1'b0,
    output reg  [39:0]   at = 40'd0,        // the word count of the first word kept
    input  wire          rclk,
    input  wire [AW-1:0] raddr,
    output reg  [W-1:0]  rdata = {W{1'b0}}
);
    (* ram_style = "block" *) reg [W-1:0] mem [0:(1<<AW)-1];
    reg          armed = 1'b0;
    reg [AW-1:0] a = {AW{1'b0}};
    wire         go = (armed && start) || now;
    wire         we = go || busy;
    always @(posedge clk) begin
        if (we) mem[go ? {AW{1'b0}} : a] <= d;
        if (arm) begin armed <= 1'b1; done <= 1'b0; end
        if (go) begin armed <= 1'b0; busy <= 1'b1; done <= 1'b0; a <= {{(AW-1){1'b0}}, 1'b1}; at <= count; end
        else if (busy) begin
            a <= a + 1'b1;
            if (&a) begin busy <= 1'b0; done <= 1'b1; end
        end
    end
    reg [W-1:0] r1 = {W{1'b0}};
    always @(posedge rclk) begin r1 <= mem[raddr]; rdata <= r1; end
endmodule
`default_nettype wire
