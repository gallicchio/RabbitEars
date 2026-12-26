// zcu102_top.v - RabbitEars in a ZCU102: 5.0 Gb/s, GTH quad 230, QPLL0 from the USER_MGT_SI570 (156.25 MHz), lane 0 = SFP0, lane 1 = SFP2.
// The board's 125 MHz oscillator runs the registers (Linux may stop the processor's pl_clk0); the wizard's transmit user clock, 250 MHz, is the word clock of
// everything else, both receivers included: their clock recovery is held on the reference (RXCDRHOLD, UG576 "RX CDR Lock to Reference").
// TX_DISABLE goes through a transistor that turns it over [UG1182 figure 3-27]: a high pin lets the module send. TX_FAULT, RX_LOS and MOD_ABS do not
// reach the FPGA, and I2C belongs to the processor (bus 1, multiplexer 0x75, channel 7 for SFP0 and 5 for SFP2).
`default_nettype none
module zcu102_top #(
    parameter integer POR = 20,                  // the transceiver rests for 2^POR periods of 8 ns after the start
    parameter integer LOWER = 0                  // 1: the two lower cages, lane 0 = SFP1, lane 1 = SFP3 (build.tcl ... lower)
) (
    input  wire        clk125_p, clk125_n,
    input  wire        gtrefclk_p, gtrefclk_n,
    input  wire [1:0]  gth_rxp, gth_rxn,
    output wire [1:0]  gth_txp, gth_txn,
    output wire [3:0]  sfp_enable,               // SFP0 to SFP3, high = TX_DISABLE low = may send
    output wire [7:0]  led
);
    localparam W = 20;
    wire        cfg, aresetn, ib;
    IBUFDS u_ib (.I(clk125_p), .IB(clk125_n), .O(ib));
    BUFG   u_bg (.I(ib), .O(cfg));
    wire [31:0] awaddr, wdata, araddr, rdata;
    wire        awvalid, awready, wvalid, wready, bvalid, bready, arvalid, arready, rvalid, rready;
    wire [1:0]  bresp, rresp;
    ps_wrapper u_ps (.axi_clk(cfg), .aresetn(aresetn),
        .M_AXI_REG_awaddr(awaddr), .M_AXI_REG_awprot(), .M_AXI_REG_awvalid(awvalid), .M_AXI_REG_awready(awready), .M_AXI_REG_wdata(wdata), .M_AXI_REG_wstrb(),
        .M_AXI_REG_wvalid(wvalid), .M_AXI_REG_wready(wready), .M_AXI_REG_bresp(bresp), .M_AXI_REG_bvalid(bvalid), .M_AXI_REG_bready(bready),
        .M_AXI_REG_araddr(araddr), .M_AXI_REG_arprot(), .M_AXI_REG_arvalid(arvalid), .M_AXI_REG_arready(arready),
        .M_AXI_REG_rdata(rdata), .M_AXI_REG_rresp(rresp), .M_AXI_REG_rvalid(rvalid), .M_AXI_REG_rready(rready));

    wire           clk;                          // word clock, 250 MHz
    wire [2*W-1:0] txdata, rxdata;
    wire [45:0]    gc;
    wire [2:0]     gt_reset;
    wire [1:0]     tx_dis, power, txpma, rxpma;
    wire           align_done, align_bad;        // the serializers against the word clock
    wire [5:0]     rxbuf;
    wire           tx_active, tx_done, rx_done, stable, qlock;
    wire [15:0]    gt_status = {qlock, stable, rx_done, tx_done, rxbuf[5:3], 2'b00, power[1], rxbuf[2:0], align_bad, align_done, power[0]};
    // each flag through its own synchronizer before they are combined: a glitch here must not let the module send
    wire [6:0]     ok_s;
    cdc_sync #(.W(7)) u_ok (.clk(cfg), .d({~align_bad, align_done, qlock, rx_done, tx_done, power}), .q(ok_s));
    wire [1:0]     ok = {2{&ok_s[6:2]}} & ok_s[1:0];
    re_core #(.W(W), .WPC(8), .IFP(4), .CODE_AW(13), .CAP_AW(13), .TABLE("ddc.mem"), .BOARD(2), .CFG_HZ(125000000), .SWING(20)) u_core (
        .cfg_clk(cfg), .cfg_rstn(aresetn),
        .s_axi_awaddr(awaddr[15:0]), .s_axi_awvalid(awvalid), .s_axi_awready(awready), .s_axi_wdata(wdata), .s_axi_wvalid(wvalid), .s_axi_wready(wready),
        .s_axi_bresp(bresp), .s_axi_bvalid(bvalid), .s_axi_bready(bready), .s_axi_araddr(araddr[15:0]), .s_axi_arvalid(arvalid), .s_axi_arready(arready),
        .s_axi_rdata(rdata), .s_axi_rresp(rresp), .s_axi_rvalid(rvalid), .s_axi_rready(rready),
        .tx_dis(tx_dis), .scl_low(), .sda_low(), .rate_sel(), .scl(2'b11), .sda(2'b11), .tx_fault(2'b00), .los(2'b00), .mod_abs(2'b00),
        .gt_reset(gt_reset), .gt_status(gt_status), .gt_ok(ok), .gt_ctrl(gc),
        .clk(clk), .clk_bad(!tx_active), .stamp(1'b0), .txdata(txdata), .rxdata(rxdata));
    // the two cages that this build does not use stay disabled
    assign sfp_enable = LOWER ? {~tx_dis[1], 1'b0, ~tx_dis[0], 1'b0} : {1'b0, ~tx_dis[1], 1'b0, ~tx_dis[0]};

    reg [POR:0] por = 0;
    always @(posedge cfg) if (!por[POR]) por <= por + 1'b1;
    wire       refclk;
    IBUFDS_GTE4 #(.REFCLK_EN_TX_PATH(1'b0), .REFCLK_HROW_CK_SEL(2'b00), .REFCLK_ICNTL_RX(2'b00)) u_ref (.I(gtrefclk_p), .IB(gtrefclk_n), .CEB(1'b0), .O(refclk), .ODIV2());
    wire [1:0] txpol, rxpol;
    cdc_sync #(.W(4)) u_pol (.clk(clk), .d({gc[42], gc[19], gc[41], gc[18]}), .q({rxpol, txpol}));
    wire [1:0] eq = {gc[40], gc[17]};
    // the alignment starts when the word clock runs, by the wizard's example
    (* ASYNC_REG = "TRUE" *) reg [2:0] align_rst = 3'b111;
    always @(posedge clk or negedge tx_active) if (!tx_active) align_rst <= 3'b111; else align_rst <= {align_rst[1:0], 1'b0};
    gth_core u_gth (
        .gtwiz_buffbypass_tx_reset_in(align_rst[2]), .gtwiz_buffbypass_tx_start_user_in(1'b0), .gtwiz_buffbypass_tx_done_out(align_done), .gtwiz_buffbypass_tx_error_out(align_bad),
        .gtwiz_userclk_tx_reset_in(~(&txpma)), .gtwiz_userclk_tx_srcclk_out(), .gtwiz_userclk_tx_usrclk_out(), .gtwiz_userclk_tx_usrclk2_out(clk),
        .gtwiz_userclk_tx_active_out(tx_active), .gtwiz_userclk_rx_active_in(tx_active),
        .gtwiz_reset_clk_freerun_in(cfg), .gtwiz_reset_all_in(!por[POR] || gt_reset[2] || !aresetn),
        .gtwiz_reset_tx_pll_and_datapath_in(gt_reset[0]), .gtwiz_reset_tx_datapath_in(1'b0),
        .gtwiz_reset_rx_pll_and_datapath_in(1'b0), .gtwiz_reset_rx_datapath_in(gt_reset[1]),
        .gtwiz_reset_rx_cdr_stable_out(stable), .gtwiz_reset_tx_done_out(tx_done), .gtwiz_reset_rx_done_out(rx_done),
        .gtwiz_userdata_tx_in(txdata), .gtwiz_userdata_rx_out(rxdata),
        .gtrefclk00_in(refclk), .qpll0lock_out(qlock), .qpll0outclk_out(), .qpll0outrefclk_out(),
        .gthrxn_in(gth_rxn), .gthrxp_in(gth_rxp), .gthtxn_out(gth_txn), .gthtxp_out(gth_txp),
        .loopback_in({gc[45:43], gc[22:20]}), .rxcdrhold_in({gc[39], gc[16]}), .rxcdrovrden_in(2'b00),
        .rxlpmgchold_in(eq), .rxlpmhfhold_in(eq), .rxlpmlfhold_in(eq), .rxlpmoshold_in(eq),
        .rxpolarity_in(rxpol), .txpolarity_in(txpol),
        .rxusrclk_in({2{clk}}), .rxusrclk2_in({2{clk}}),
        .txdiffctrl_in({gc[27:23], gc[4:0]}), .txpostcursor_in({gc[32:28], gc[9:5]}), .txprecursor_in({gc[37:33], gc[14:10]}),
        .gtpowergood_out(power), .rxbufstatus_out(rxbuf), .rxoutclk_out(), .rxpmaresetdone_out(rxpma), .txpmaresetdone_out(txpma));

    reg [27:0] beat = 28'd0;
    always @(posedge clk) beat <= beat + 28'd1;
    assign led = {2'b00, ~tx_dis[1], ~tx_dis[0], rx_done, tx_done, qlock, beat[27]};     // 4 and 5: sending
endmodule
`default_nettype wire
