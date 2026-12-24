// ps_wrapper.v - stands in for the processor in the transceiver simulations (run.sh): the register clock, the reset, and an AXI4-Lite master with two tasks.
// Both boards' tops use a module of this name; the ports are the two boards' together.
`timescale 1ps/1ps
`default_nettype none
module ps_wrapper (
    inout wire [14:0] DDR_addr, inout wire [2:0] DDR_ba, inout wire DDR_cas_n, DDR_ck_n, DDR_ck_p, DDR_cke, DDR_cs_n, inout wire [3:0] DDR_dm, inout wire [31:0] DDR_dq,
    inout wire [3:0] DDR_dqs_n, DDR_dqs_p, inout wire DDR_odt, DDR_ras_n, DDR_reset_n, DDR_we_n, FIXED_IO_ddr_vrn, FIXED_IO_ddr_vrp, inout wire [53:0] FIXED_IO_mio,
    inout wire FIXED_IO_ps_clk, FIXED_IO_ps_porb, FIXED_IO_ps_srstb,
    output wire fclk, input wire axi_clk, output reg aresetn,
    output reg [31:0] M_AXI_REG_awaddr, output wire [2:0] M_AXI_REG_awprot, output reg M_AXI_REG_awvalid, input wire M_AXI_REG_awready, output reg [31:0] M_AXI_REG_wdata,
    output wire [3:0] M_AXI_REG_wstrb, output reg M_AXI_REG_wvalid, input wire M_AXI_REG_wready, input wire [1:0] M_AXI_REG_bresp, input wire M_AXI_REG_bvalid, output reg M_AXI_REG_bready,
    output reg [31:0] M_AXI_REG_araddr, output wire [2:0] M_AXI_REG_arprot, output reg M_AXI_REG_arvalid, input wire M_AXI_REG_arready, input wire [31:0] M_AXI_REG_rdata,
    input wire [1:0] M_AXI_REG_rresp, input wire M_AXI_REG_rvalid, output reg M_AXI_REG_rready
);
    reg osc = 0;
    always #4000 osc = ~osc;
    assign fclk = osc;
`ifdef ZCU102
    wire c = axi_clk;
`else
    wire c = osc;
`endif
    assign M_AXI_REG_awprot = 0; assign M_AXI_REG_arprot = 0; assign M_AXI_REG_wstrb = 15;
    initial begin
        aresetn = 0; M_AXI_REG_awvalid = 0; M_AXI_REG_wvalid = 0; M_AXI_REG_bready = 1; M_AXI_REG_arvalid = 0; M_AXI_REG_rready = 1; M_AXI_REG_awaddr = 0; M_AXI_REG_wdata = 0; M_AXI_REG_araddr = 0;
        #1000000 aresetn = 1;
    end
    task wr(input [15:0] a, input [31:0] d); begin
        @(posedge c) #100 M_AXI_REG_awaddr = a; M_AXI_REG_wdata = d; M_AXI_REG_awvalid = 1; M_AXI_REG_wvalid = 1;
        while (!(M_AXI_REG_awready && M_AXI_REG_wready)) @(posedge c) #100;
        @(posedge c) #100 M_AXI_REG_awvalid = 0; M_AXI_REG_wvalid = 0;
        while (!M_AXI_REG_bvalid) @(posedge c) #100;
        @(posedge c) #100;
    end endtask
    task rd(input [15:0] a, output [31:0] d); begin
        @(posedge c) #100 M_AXI_REG_araddr = a; M_AXI_REG_arvalid = 1;
        while (!M_AXI_REG_arready) @(posedge c) #100;
        @(posedge c) #100 M_AXI_REG_arvalid = 0;
        while (!M_AXI_REG_rvalid) @(posedge c) #100;
        d = M_AXI_REG_rdata;
        @(posedge c) #100;
    end endtask
endmodule
`default_nettype wire
