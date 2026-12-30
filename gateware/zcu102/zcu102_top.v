// zcu102_top.v - RabbitEars in a ZCU102, all four cages: 5.0 Gb/s, GTH quad 230, QPLL0 from the USER_MGT_SI570 (156.25 MHz), transceivers 0 to 3 = SFP0 to SFP3.
// Two copies of the core, each with registers, a watchdog and two lanes of its own, so that each looks to the software like a board with two cages:
//   the upper two cages   registers at 0x8000_0000, lane 0 = SFP0, lane 1 = SFP2          the lower two   0x8000_8000, lane 0 = SFP1, lane 1 = SFP3
// They share the word clock and count it alike: one moment has one number in both. They share the transceivers' resets as well: a reset asked for by either reaches all four lanes.
// The board's 125 MHz oscillator runs the registers (Linux may stop the processor's pl_clk0); the wizard's transmit user clock, 250 MHz, is the word clock of
// everything else, the receivers included: their clock recovery is held on the reference (RXCDRHOLD, UG576 "RX CDR Lock to Reference").
// TX_DISABLE goes through a transistor that turns it over [UG1182 figure 3-27]: a high pin lets the module send. TX_FAULT, RX_LOS and MOD_ABS do not
// reach the FPGA, and I2C belongs to the processor (bus 1, multiplexer 0x75, channels 7, 6, 5, 4 for SFP0 to SFP3).
`default_nettype none
module zcu102_top #(
    parameter integer POR = 20                   // the transceivers rest for 2^POR periods of 8 ns after the start
) (
    input  wire        clk125_p, clk125_n,
    input  wire        gtrefclk_p, gtrefclk_n,
    input  wire [3:0]  gth_rxp, gth_rxn,
    output wire [3:0]  gth_txp, gth_txn,
    output wire [3:0]  sfp_enable,               // SFP0 to SFP3, high = TX_DISABLE low = may send
    output wire [7:0]  led
);
    localparam W = 20;
    wire        cfg, aresetn, ib;
    IBUFDS u_ib (.I(clk125_p), .IB(clk125_n), .O(ib));
    BUFG   u_bg (.I(ib), .O(cfg));
    wire [31:0] awaddr, wdata, araddr, rdata;
    wire        awvalid, awready, wvalid, wready, bvalid, bready, arvalid, arready, rvalid, rready;
    ps_wrapper u_ps (.axi_clk(cfg), .aresetn(aresetn),
        .M_AXI_REG_awaddr(awaddr), .M_AXI_REG_awprot(), .M_AXI_REG_awvalid(awvalid), .M_AXI_REG_awready(awready), .M_AXI_REG_wdata(wdata), .M_AXI_REG_wstrb(),
        .M_AXI_REG_wvalid(wvalid), .M_AXI_REG_wready(wready), .M_AXI_REG_bresp(2'b00), .M_AXI_REG_bvalid(bvalid), .M_AXI_REG_bready(bready),
        .M_AXI_REG_araddr(araddr), .M_AXI_REG_arprot(), .M_AXI_REG_arvalid(arvalid), .M_AXI_REG_arready(arready),
        .M_AXI_REG_rdata(rdata), .M_AXI_REG_rresp(2'b00), .M_AXI_REG_rvalid(rvalid), .M_AXI_REG_rready(rready));
    wire [1:0]  hawv, hawr, hwv, hwr, hbv, harv, harr, hrv;     // the two halves
    wire [63:0] hrd;
    axil_split u_split (.clk(cfg), .rstn(aresetn), .awsel(awaddr[15]), .awvalid(awvalid), .wvalid(wvalid), .bready(bready), .arsel(araddr[15]), .arvalid(arvalid), .rready(rready),
        .awready(awready), .wready(wready), .bvalid(bvalid), .arready(arready), .rvalid(rvalid), .rdata(rdata),
        .s_awvalid(hawv), .s_wvalid(hwv), .s_arvalid(harv), .s_awready(hawr), .s_wready(hwr), .s_bvalid(hbv), .s_arready(harr), .s_rvalid(hrv), .s_rdata(hrd));

    wire           clk;                          // word clock, 250 MHz
    wire [4*W-1:0] txdata, rxdata;
    wire [3:0]     power, txpma, rxpma, cdrhold, eq, txpol, rxpol, txpol_c, rxpol_c;
    wire [11:0]    rxbuf, loopback;
    wire [19:0]    swing, post, pre;
    wire [5:0]     hreset;
    wire [2:0]     gt_reset = hreset[2:0] | hreset[5:3];
    wire           align_done, align_bad;        // the serializers against the word clock
    wire           tx_active, tx_done, rx_done, stable, qlock;
    // Both halves' counters start in the same word, so what holds them must let go of both in the same word: its end comes from a register in the word clock.
    (* ASYNC_REG = "TRUE" *) reg [2:0] align_rst = 3'b111;
    always @(posedge clk or negedge tx_active) if (!tx_active) align_rst <= 3'b111; else align_rst <= {align_rst[1:0], 1'b0};
    reg [27:0]     beat = 28'd0;
    always @(posedge clk) beat <= beat + 28'd1;

    genvar h, n;
    generate for (h = 0; h < 2; h = h + 1) begin : g_half
        wire [45:0]    gc;
        wire [1:0]     tx_dis;
        wire [2*W-1:0] txd;
        wire [15:0]    gt_status = {qlock, stable, rx_done, tx_done, rxbuf[3*(h+2) +: 3], 2'b00, power[h+2], rxbuf[3*h +: 3], align_bad, align_done, power[h]};
        // each flag through its own synchronizer before they are combined: a glitch here must not let the module send
        wire [6:0]     ok_s;
        cdc_sync #(.W(7)) u_ok (.clk(cfg), .d({~align_bad, align_done, qlock, rx_done, tx_done, power[h+2], power[h]}), .q(ok_s));
        wire [1:0]     ok = {2{&ok_s[6:2]}} & ok_s[1:0];
        re_core #(.W(W), .WPC(8), .IFP(4), .CODE_AW(13), .CAP_AW(13), .TABLE("ddc.mem"), .BOARD(2), .CFG_HZ(125000000), .SWING(20), .GATE(0)) u_core (
            .cfg_clk(cfg), .cfg_rstn(aresetn),
            .s_axi_awaddr({1'b0, awaddr[14:0]}), .s_axi_awvalid(hawv[h]), .s_axi_awready(hawr[h]), .s_axi_wdata(wdata), .s_axi_wvalid(hwv[h]), .s_axi_wready(hwr[h]),
            .s_axi_bresp(), .s_axi_bvalid(hbv[h]), .s_axi_bready(bready), .s_axi_araddr({1'b0, araddr[14:0]}), .s_axi_arvalid(harv[h]), .s_axi_arready(harr[h]),
            .s_axi_rdata(hrd[32*h +: 32]), .s_axi_rresp(), .s_axi_rvalid(hrv[h]), .s_axi_rready(rready),
            .tx_dis(tx_dis), .scl_low(), .sda_low(), .rate_sel(), .scl(2'b11), .sda(2'b11), .tx_fault(2'b00), .los(2'b00), .mod_abs(2'b00),
            .gt_reset(hreset[3*h +: 3]), .gt_status(gt_status), .gt_ok(ok), .gt_ctrl(gc),
            // the stamp comes to both halves at once, twice a second: their registers 30 and 34 must read the same, which shows that they count alike
            .clk(clk), .clk_bad(align_rst[2]), .stamp(beat[26]), .txdata(txd), .rxdata({rxdata[W*(h+2) +: W], rxdata[W*h +: W]}));
        for (n = 0; n < 2; n = n + 1) begin : g_n
            localparam c = h + 2 * n;            // the cage, and the transceiver in the quad
            assign sfp_enable[c]      = ~tx_dis[n];
            assign txdata[W*c +: W]   = txd[W*n +: W];
            assign swing[5*c +: 5]    = gc[23*n +: 5];
            assign post[5*c +: 5]     = gc[23*n + 5 +: 5];
            assign pre[5*c +: 5]      = gc[23*n + 10 +: 5];
            assign cdrhold[c]         = gc[23*n + 16];
            assign eq[c]              = gc[23*n + 17];
            assign txpol_c[c]         = gc[23*n + 18];
            assign rxpol_c[c]         = gc[23*n + 19];
            assign loopback[3*c +: 3] = gc[23*n + 20 +: 3];
        end
    end endgenerate

    reg [POR:0] por = 0;
    always @(posedge cfg) if (!por[POR]) por <= por + 1'b1;
    wire       refclk;
    IBUFDS_GTE4 #(.REFCLK_EN_TX_PATH(1'b0), .REFCLK_HROW_CK_SEL(2'b00), .REFCLK_ICNTL_RX(2'b00)) u_ref (.I(gtrefclk_p), .IB(gtrefclk_n), .CEB(1'b0), .O(refclk), .ODIV2());
    cdc_sync #(.W(8)) u_pol (.clk(clk), .d({rxpol_c, txpol_c}), .q({rxpol, txpol}));
    gth_core u_gth (
        // the alignment starts when the word clock runs, by the wizard's example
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
        .loopback_in(loopback), .rxcdrhold_in(cdrhold), .rxcdrovrden_in(4'b0000),
        .rxlpmgchold_in(eq), .rxlpmhfhold_in(eq), .rxlpmlfhold_in(eq), .rxlpmoshold_in(eq),
        .rxpolarity_in(rxpol), .txpolarity_in(txpol),
        .rxusrclk_in({4{clk}}), .rxusrclk2_in({4{clk}}),
        .txdiffctrl_in(swing), .txpostcursor_in(post), .txprecursor_in(pre),
        .gtpowergood_out(power), .rxbufstatus_out(rxbuf), .rxoutclk_out(), .rxpmaresetdone_out(rxpma), .txpmaresetdone_out(txpma));

    assign led = {sfp_enable, rx_done, tx_done, qlock, beat[27]};         // 4 to 7: SFP0 to SFP3 sending
endmodule
`default_nettype wire
