// axil_split.v - one AXI4-Lite master before two slaves of the kind of axil_regs.v, which take the address and the data of a write in one cycle. sel picks the slave: an address bit.
// Addresses and written data go to both slaves directly; here are only the lines that say when. One write and one read at a time: a second one waits until the first is answered,
// whichever slave it is for, so that two answers can never meet.
`default_nettype none
module axil_split (
    input  wire        clk, rstn,
    input  wire        awsel, awvalid, wvalid, bready, arsel, arvalid, rready,
    output wire        awready, wready, bvalid, arready, rvalid,
    output wire [31:0] rdata,
    output wire [1:0]  s_awvalid, s_wvalid, s_arvalid,          // to the slaves; bready and rready go to both
    input  wire [1:0]  s_awready, s_wready, s_bvalid, s_arready, s_rvalid,
    input  wire [63:0] s_rdata
);
    reg  reading = 1'b0;                                        // a read has been taken and not yet answered
    wire go = awvalid && wvalid && !(|s_bvalid);
    assign s_awvalid = {go && awsel, go && !awsel};
    assign s_wvalid  = s_awvalid;
    assign awready   = |s_awready;
    assign wready    = |s_wready;
    assign bvalid    = |s_bvalid;
    assign s_arvalid = {arvalid && !reading && arsel, arvalid && !reading && !arsel};
    assign arready   = |s_arready;
    assign rvalid    = |s_rvalid;
    assign rdata     = s_rvalid[1] ? s_rdata[63:32] : s_rdata[31:0];
    always @(posedge clk) begin
        if (arvalid && arready) reading <= 1'b1;
        else if (rvalid && rready) reading <= 1'b0;
        if (!rstn) reading <= 1'b0;
    end
endmodule
`default_nettype wire
