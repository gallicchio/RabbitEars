// brain1_top.v - RabbitEars in an Opal Kelly Brain-1 with the SZG-DUALSFP pod on Port B: 2.5 Gb/s, GTP quad 112, lane 0 = SFP1, lane 1 = SFP2.
// The processor's 125 MHz clock runs the registers; lane 0's TXOUTCLK, 125 MHz from the pod's oscillator, is the word clock of everything else, both
// receivers included: their clock recovery is held on the reference (RXCDRHOLD, UG482 "RX CDR Lock to Reference"), so they run on the same clock.
`default_nettype none
module brain1_top (
    inout  wire [14:0] DDR_addr,
    inout  wire [2:0]  DDR_ba,
    inout  wire        DDR_cas_n, DDR_ck_n, DDR_ck_p, DDR_cke, DDR_cs_n,
    inout  wire [3:0]  DDR_dm,
    inout  wire [31:0] DDR_dq,
    inout  wire [3:0]  DDR_dqs_n, DDR_dqs_p,
    inout  wire        DDR_odt, DDR_ras_n, DDR_reset_n, DDR_we_n,
    inout  wire        FIXED_IO_ddr_vrn, FIXED_IO_ddr_vrp,
    inout  wire [53:0] FIXED_IO_mio,
    inout  wire        FIXED_IO_ps_clk, FIXED_IO_ps_porb, FIXED_IO_ps_srstb,
    input  wire        refclk0_p, refclk0_n,     // 125 MHz from the pod
    input  wire        refclk1_p, refclk1_n,     // not connected on the board; the wizard's shared logic buffers both
    input  wire [1:0]  gtp_rxp, gtp_rxn,
    output wire [1:0]  gtp_txp, gtp_txn,
    output wire [1:0]  sfp_tx_disable, sfp_rate_select,
    input  wire [1:0]  sfp_tx_fault, sfp_los, sfp_mod_abs,
    inout  wire [1:0]  sfp_scl, sfp_sda,
    output wire [7:0]  led
);
    localparam W = 20;
    wire        cfg, aresetn;
    wire [31:0] awaddr, wdata, araddr, rdata;
    wire        awvalid, awready, wvalid, wready, bvalid, bready, arvalid, arready, rvalid, rready;
    wire [1:0]  bresp, rresp;
    ps_wrapper u_ps (
        .DDR_addr(DDR_addr), .DDR_ba(DDR_ba), .DDR_cas_n(DDR_cas_n), .DDR_ck_n(DDR_ck_n), .DDR_ck_p(DDR_ck_p), .DDR_cke(DDR_cke), .DDR_cs_n(DDR_cs_n), .DDR_dm(DDR_dm),
        .DDR_dq(DDR_dq), .DDR_dqs_n(DDR_dqs_n), .DDR_dqs_p(DDR_dqs_p), .DDR_odt(DDR_odt), .DDR_ras_n(DDR_ras_n), .DDR_reset_n(DDR_reset_n), .DDR_we_n(DDR_we_n),
        .FIXED_IO_ddr_vrn(FIXED_IO_ddr_vrn), .FIXED_IO_ddr_vrp(FIXED_IO_ddr_vrp), .FIXED_IO_mio(FIXED_IO_mio), .FIXED_IO_ps_clk(FIXED_IO_ps_clk),
        .FIXED_IO_ps_porb(FIXED_IO_ps_porb), .FIXED_IO_ps_srstb(FIXED_IO_ps_srstb), .fclk(cfg), .aresetn(aresetn),
        .M_AXI_REG_awaddr(awaddr), .M_AXI_REG_awprot(), .M_AXI_REG_awvalid(awvalid), .M_AXI_REG_awready(awready), .M_AXI_REG_wdata(wdata), .M_AXI_REG_wstrb(),
        .M_AXI_REG_wvalid(wvalid), .M_AXI_REG_wready(wready), .M_AXI_REG_bresp(bresp), .M_AXI_REG_bvalid(bvalid), .M_AXI_REG_bready(bready),
        .M_AXI_REG_araddr(araddr), .M_AXI_REG_arprot(), .M_AXI_REG_arvalid(arvalid), .M_AXI_REG_arready(arready),
        .M_AXI_REG_rdata(rdata), .M_AXI_REG_rresp(rresp), .M_AXI_REG_rvalid(rvalid), .M_AXI_REG_rready(rready));

    wire             clk;                        // word clock
    wire [2*W-1:0]   txdata, rxdata;
    wire [45:0]      gc;
    wire [2:0]       gt_reset;
    wire [1:0]       tx_dis, scl_low, sda_low, rate_sel, scl_in, sda_in;
    wire [1:0]       tx_fsm, rx_fsm, tx_done, rx_done;
    wire [2:0]       rxbuf [0:1];
    wire             lock, lost;
    wire [15:0]      gt_status = {lost, lock, rxbuf[1], 2'b00, rx_fsm[1], tx_fsm[1], rxbuf[0], 2'b00, rx_fsm[0], tx_fsm[0]};
    // each flag through its own synchronizer before they are combined: a glitch here must not let the module send
    // tx_fsm: the start-up is over, the serializer's alignment to the word clock with it
    wire [6:0]       ok_s;
    cdc_sync #(.W(7)) u_ok (.clk(cfg), .d({tx_fsm, lock, rx_done, tx_done}), .q(ok_s));
    wire [1:0]       ok = ok_s[1:0] & ok_s[3:2] & {2{ok_s[4]}} & ok_s[6:5];
    reg              clk_bad = 1'b1;             // from a register: it resets the word clock's counters at any moment, so no glitch may reach it
    always @(posedge cfg) clk_bad <= !(&tx_fsm);
    re_core #(.W(W), .WPC(4), .IFP(2), .CODE_AW(12), .CAP_AW(12), .TABLE("ddc.mem"), .BOARD(1), .CFG_HZ(125000000), .SWING(8), .GATE(0)) u_core (
        .cfg_clk(cfg), .cfg_rstn(aresetn),
        .s_axi_awaddr(awaddr[15:0]), .s_axi_awvalid(awvalid), .s_axi_awready(awready), .s_axi_wdata(wdata), .s_axi_wvalid(wvalid), .s_axi_wready(wready),
        .s_axi_bresp(bresp), .s_axi_bvalid(bvalid), .s_axi_bready(bready), .s_axi_araddr(araddr[15:0]), .s_axi_arvalid(arvalid), .s_axi_arready(arready),
        .s_axi_rdata(rdata), .s_axi_rresp(rresp), .s_axi_rvalid(rvalid), .s_axi_rready(rready),
        .tx_dis(tx_dis), .scl_low(scl_low), .sda_low(sda_low), .rate_sel(rate_sel), .scl(scl_in), .sda(sda_in), .tx_fault(sfp_tx_fault), .los(sfp_los), .mod_abs(sfp_mod_abs),
        .gt_reset(gt_reset), .gt_status(gt_status), .gt_ok(ok), .gt_ctrl(gc),
        .clk(clk), .clk_bad(clk_bad), .stamp(1'b0), .txdata(txdata), .rxdata(rxdata));
    assign sfp_tx_disable = tx_dis;
    assign sfp_rate_select = rate_sel;

    wire [1:0] txpol, rxpol;
    cdc_sync #(.W(4)) u_pol (.clk(clk), .d({gc[42], gc[19], gc[41], gc[18]}), .q({rxpol, txpol}));
    gtp_core u_gtp (
        .sysclk_in(cfg), .soft_reset_tx_in(gt_reset[0] | gt_reset[2]), .soft_reset_rx_in(gt_reset[1] | gt_reset[2]), .dont_reset_on_data_error_in(1'b1),
        .q0_clk0_gtrefclk_pad_p_in(refclk0_p), .q0_clk0_gtrefclk_pad_n_in(refclk0_n), .q0_clk1_gtrefclk_pad_p_in(refclk1_p), .q0_clk1_gtrefclk_pad_n_in(refclk1_n),
        // lane 0, SFP1
        .gt0_tx_fsm_reset_done_out(tx_fsm[0]), .gt0_rx_fsm_reset_done_out(rx_fsm[0]), .gt0_data_valid_in(1'b1),
        .gt0_txusrclk_out(), .gt0_txusrclk2_out(clk), .gt0_rxusrclk_out(), .gt0_rxusrclk2_out(),
        .gt0_drpaddr_in(9'd0), .gt0_drpdi_in(16'd0), .gt0_drpdo_out(), .gt0_drpen_in(1'b0), .gt0_drprdy_out(), .gt0_drpwe_in(1'b0),
        .gt0_loopback_in(gc[22:20]), .gt0_eyescanreset_in(1'b0), .gt0_eyescantrigger_in(1'b0), .gt0_eyescandataerror_out(),
        .gt0_rxuserrdy_in(1'b1), .gt0_txuserrdy_in(1'b1), .gt0_rxcdrhold_in(gc[16]),
        .gt0_rxdata_out(rxdata[W-1:0]), .gt0_txdata_in(txdata[W-1:0]),
        .gt0_gtprxp_in(gtp_rxp[0]), .gt0_gtprxn_in(gtp_rxn[0]), .gt0_gtptxp_out(gtp_txp[0]), .gt0_gtptxn_out(gtp_txn[0]),
        .gt0_rxbufstatus_out(rxbuf[0]), .gt0_dmonitorout_out(),
        .gt0_rxlpmhfhold_in(gc[17]), .gt0_rxlpmlfhold_in(gc[17]),
        .gt0_rxoutclkfabric_out(), .gt0_txoutclkfabric_out(), .gt0_txoutclkpcs_out(),
        .gt0_gtrxreset_in(1'b0), .gt0_gttxreset_in(1'b0), .gt0_rxlpmreset_in(1'b0), .gt0_rxpmareset_in(1'b0),
        .gt0_rxpolarity_in(rxpol[0]), .gt0_txpolarity_in(txpol[0]), .gt0_rxresetdone_out(rx_done[0]), .gt0_txresetdone_out(tx_done[0]),
        .gt0_txdiffctrl_in(gc[3:0]), .gt0_txpostcursor_in(gc[9:5]), .gt0_txprecursor_in(gc[14:10]),
        // lane 1, SFP2
        .gt1_tx_fsm_reset_done_out(tx_fsm[1]), .gt1_rx_fsm_reset_done_out(rx_fsm[1]), .gt1_data_valid_in(1'b1),
        .gt1_txusrclk_out(), .gt1_txusrclk2_out(), .gt1_rxusrclk_out(), .gt1_rxusrclk2_out(),
        .gt1_drpaddr_in(9'd0), .gt1_drpdi_in(16'd0), .gt1_drpdo_out(), .gt1_drpen_in(1'b0), .gt1_drprdy_out(), .gt1_drpwe_in(1'b0),
        .gt1_loopback_in(gc[45:43]), .gt1_eyescanreset_in(1'b0), .gt1_eyescantrigger_in(1'b0), .gt1_eyescandataerror_out(),
        .gt1_rxuserrdy_in(1'b1), .gt1_txuserrdy_in(1'b1), .gt1_rxcdrhold_in(gc[39]),
        .gt1_rxdata_out(rxdata[2*W-1:W]), .gt1_txdata_in(txdata[2*W-1:W]),
        .gt1_gtprxp_in(gtp_rxp[1]), .gt1_gtprxn_in(gtp_rxn[1]), .gt1_gtptxp_out(gtp_txp[1]), .gt1_gtptxn_out(gtp_txn[1]),
        .gt1_rxbufstatus_out(rxbuf[1]), .gt1_dmonitorout_out(),
        .gt1_rxlpmhfhold_in(gc[40]), .gt1_rxlpmlfhold_in(gc[40]),
        .gt1_rxoutclkfabric_out(), .gt1_txoutclkfabric_out(), .gt1_txoutclkpcs_out(),
        .gt1_gtrxreset_in(1'b0), .gt1_gttxreset_in(1'b0), .gt1_rxlpmreset_in(1'b0), .gt1_rxpmareset_in(1'b0),
        .gt1_rxpolarity_in(rxpol[1]), .gt1_txpolarity_in(txpol[1]), .gt1_rxresetdone_out(rx_done[1]), .gt1_txresetdone_out(tx_done[1]),
        .gt1_txdiffctrl_in(gc[26:23]), .gt1_txpostcursor_in(gc[32:28]), .gt1_txprecursor_in(gc[37:33]),
        .gt0_pll0reset_out(), .gt0_pll0outclk_out(), .gt0_pll0outrefclk_out(), .gt0_pll0lock_out(lock), .gt0_pll0refclklost_out(lost), .gt0_pll1outclk_out(), .gt0_pll1outrefclk_out());

    genvar g;
    generate for (g = 0; g < 2; g = g + 1) begin : g_i2c
        IOBUF u_scl (.IO(sfp_scl[g]), .I(1'b0), .T(~scl_low[g]), .O(scl_in[g]));
        IOBUF u_sda (.IO(sfp_sda[g]), .I(1'b0), .T(~sda_low[g]), .O(sda_in[g]));
    end endgenerate

    reg [26:0] beat = 27'd0;
    always @(posedge clk) beat <= beat + 27'd1;
    assign led = {~tx_dis[1], ~tx_dis[0], ~sfp_mod_abs[1], ~sfp_mod_abs[0], rx_done[1] & tx_done[1], rx_done[0] & tx_done[0], lock, beat[26]};   // the last two: sending
endmodule
`default_nettype wire
