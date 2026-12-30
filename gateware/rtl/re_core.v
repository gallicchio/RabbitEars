// re_core.v - RabbitEars host gateware, the part that is the same on every board: two modules, one word clock, one register file.
// The board's top adds the processor, the transceivers and the pins.
//   000 ID "RBTE"   004 [7:0] bits a word [11:8] IFP [15:12] words a chip [19:16] board [23:20] received samples a word / 4 [31:24] version   008 [2:0] resets for the transceiver
//   00C transceiver's status   010 write: feed the watchdog, milliseconds; read: what is left   014, 018 word count (reading 014 keeps the high half); after 1099511623999 comes 0
//   01C word clock in 2^FREQ_LOG2 register clocks   020 the same gate   024 register clock, Hz
//   028 side-band out, a byte a lane: [0] pull SCL low [1] pull SDA low [2] RATE_SEL   02C side-band in: [0] SCL [1] SDA [2] TX_FAULT [3] LOS [4] MOD_ABS [5] TX_DISABLE
//   030, 034 word count at the last stamp (reading 030 keeps the high half)   038 [15:0] number of stamps
//   100-1FF lane 0, 200-2FF lane 1 (re_lane.v)
`default_nettype none
module re_core #(
    parameter W = 20, parameter RXW = W, parameter LANES = 2, parameter WPC = 8, parameter NCHIP = 1000, parameter IFP = 4, parameter CODE_AW = 13, parameter CAP_AW = 13, parameter FIFO_AW = 9,
    parameter TABLE = "ddc.mem", parameter integer BOARD = 0, parameter integer CFG_HZ = 125000000, parameter integer HOLD = CFG_HZ / 20,
    parameter integer FREQ_LOG2 = 24, parameter integer STAT_LOG2 = 20,
    parameter integer GATE = 1,             // 1: a reset of the transmitters first stops the reading of the block RAMs on the word clock (below). For a host with one core
    parameter integer SWING = 8             // the transmitter's swing as it wakes: H7 wants 500 to 1200 mV. GTP: 8 is 743 mV; GTH: 8 is only 396, 20 is 765
) (
    input  wire          cfg_clk, cfg_rstn,
    input  wire [15:0]   s_axi_awaddr,
    input  wire          s_axi_awvalid,
    output wire          s_axi_awready,
    input  wire [31:0]   s_axi_wdata,
    input  wire          s_axi_wvalid,
    output wire          s_axi_wready,
    output wire [1:0]    s_axi_bresp,
    output wire          s_axi_bvalid,
    input  wire          s_axi_bready,
    input  wire [15:0]   s_axi_araddr,
    input  wire          s_axi_arvalid,
    output wire          s_axi_arready,
    output wire [31:0]   s_axi_rdata,
    output wire [1:0]    s_axi_rresp,
    output wire          s_axi_rvalid,
    input  wire          s_axi_rready,
    // side band, one bit a lane, in pins already the right way up
    output wire [1:0]    tx_dis,            // 1 = must not send
    output wire [1:0]    scl_low, sda_low, rate_sel,
    input  wire [1:0]    scl, sda, tx_fault, los, mod_abs,
    // transceiver
    output wire [2:0]    gt_reset,          // 0 transmitters, 1 receivers, 2 everything
    input  wire [15:0]   gt_status,
    input  wire [1:0]    gt_ok,
    output wire [45:0]   gt_ctrl,           // 23 bits a lane (re_lane.v, register 04)
    input  wire          clk,               // word clock
    input  wire          clk_bad,           // any moment: the word clock is stopped or not yet steady, as in a reset of the transmitters. Tie to 0 where that cannot be
    input  wire          stamp,             // in the word clock: its rising edge keeps the word count (a second's beginning, an event)
    output wire [2*W-1:0] txdata,
    input  wire [2*RXW-1:0] rxdata
);
    localparam integer CODE_WORDS = NCHIP * WPC, RXCODE = RXW / 4;
    wire        wr, rd, rd_done;
    wire [15:0] wa, ra;
    wire [31:0] wd;
    reg  [31:0] rq = 32'd0;
    axil_regs #(.AW(16)) u_axil (.clk(cfg_clk), .rstn(cfg_rstn),
        .s_axi_awaddr(s_axi_awaddr), .s_axi_awvalid(s_axi_awvalid), .s_axi_awready(s_axi_awready), .s_axi_wdata(s_axi_wdata), .s_axi_wvalid(s_axi_wvalid), .s_axi_wready(s_axi_wready),
        .s_axi_bresp(s_axi_bresp), .s_axi_bvalid(s_axi_bvalid), .s_axi_bready(s_axi_bready), .s_axi_araddr(s_axi_araddr), .s_axi_arvalid(s_axi_arvalid), .s_axi_arready(s_axi_arready),
        .s_axi_rdata(s_axi_rdata), .s_axi_rresp(s_axi_rresp), .s_axi_rvalid(s_axi_rvalid), .s_axi_rready(s_axi_rready),
        .wr_en(wr), .wr_addr(wa), .wr_data(wd), .rd_en(rd), .rd_done(rd_done), .rd_addr(ra), .rd_data(rq));

    // ---- one time for both lanes
    // The count begins again at TURN and not at 2^40: everything that follows from it (the code's word, the oscillator, the IF phase, bit 5 for the clock's guard) has to come out even there.
    // 2^40 is 3776 words more than whole codes; the code stood that far off its count from 73 minutes after the start on, and no lane could be joined any more (2026-12-25, a long run)
    localparam [39:0] TURN = 40'd1099511624000;
    reg [39:0]        count /*verilator public_flat_rw*/ = 40'd0;      // the simulator starts it late when asked to
    reg               last = 1'b0;          // this is the last word before it begins again
    reg [CODE_AW-1:0] code_idx = {CODE_AW{1'b0}};
    reg               lo_idx = 1'b0;
    reg [4:0]         if_phase = 5'd0;
    // The four belong together: everything that is measured supposes that they were 0 in the same word. A clock that is cut in the middle of a period can move one of them and not the
    // others (once, on 2026-12-25, a ZCU102's code stood two words off its count until the next load), so all of them wait at 0 until the clock is steady again.
    (* ASYNC_REG = "TRUE" *) reg [3:0] rest = 4'hF;
    always @(posedge clk or posedge clk_bad) if (clk_bad) rest <= 4'hF; else rest <= {rest[2:0], 1'b0};
    always @(posedge clk) begin
        last     <= (count == TURN - 40'd2);
        count    <= last ? 40'd0 : count + 40'd1;
        code_idx <= (code_idx == CODE_WORDS - 1) ? {CODE_AW{1'b0}} : code_idx + 1'b1;
        lo_idx   <= ~lo_idx;
        if_phase <= (if_phase == IFP - 1) ? 5'd0 : if_phase + 5'd1;
        if (rest[3]) begin count <= 40'd0; code_idx <= {CODE_AW{1'b0}}; lo_idx <= 1'b0; if_phase <= 5'd0; end
    end
    wire [39:0] count_s;
    cdc_snapshot #(.W(40)) u_cnt (.src_clk(clk), .src_d(count), .dst_clk(cfg_clk), .dst_q(count_s));
    reg         stamp_q = 1'b0;
    reg  [55:0] stamped = 56'd0;            // number, word count
    always @(posedge clk) begin stamp_q <= stamp; if (stamp && !stamp_q) stamped <= {stamped[55:40] + 16'd1, count}; end
    wire [55:0] stamp_s;
    cdc_snapshot #(.W(56)) u_stp (.src_clk(clk), .src_d(stamped), .dst_clk(cfg_clk), .dst_q(stamp_s));
    wire [31:0] freq;
    freq_counter #(.GATE_LOG2(FREQ_LOG2)) u_f (.ref_clk(cfg_clk), .meas_clk(clk), .count(freq));

    // ---- shared registers, and the watchdog
    reg [5:0]  r_side = 6'd0;
    reg [2:0]  r_reset = 3'd0;
    reg [15:0] left = 16'd0;
    reg [19:0] tick = 20'd0;
    reg [7:0]  count_hi = 8'd0, stamp_hi = 8'd0;
    wire       ms = (tick == CFG_HZ / 1000 - 1);
    wire [15:0] gts;
    cdc_sync #(.W(16)) u_gs (.clk(cfg_clk), .d(gt_status), .q(gts));
    always @(posedge cfg_clk) begin
        tick <= ms ? 20'd0 : tick + 20'd1;
        if (ms && left != 16'd0) left <= left - 16'd1;
        if (rd && ra == 16'h0014) count_hi <= count_s[39:32];
        if (rd && ra == 16'h0030) stamp_hi <= stamp_s[39:32];
        if (wr) case (wa)
            16'h0008: r_reset <= wd[2:0];
            16'h0010: left <= (wd > 32'd1000) ? 16'd1000 : wd[15:0];
            16'h0028: r_side <= {wd[10:8], wd[2:0]};
            default: ;
        endcase
        if (!cfg_rstn) begin left <= 16'd0; r_reset <= 3'd0; r_side <= 6'd0; end
    end
    assign scl_low  = {r_side[3], r_side[0]};
    assign sda_low  = {r_side[4], r_side[1]};
    assign rate_sel = {r_side[5], r_side[2]};
    wire [11:0] side_s;
    cdc_sync #(.W(12)) u_sb (.clk(cfg_clk), .d({tx_dis[1], mod_abs[1], los[1], tx_fault[1], sda[1], scl[1], tx_dis[0], mod_abs[0], los[0], tx_fault[0], sda[0], scl[0]}), .q(side_s));

    // ---- resets, and rest for the memories meanwhile
    // A block RAM loses words for good when it is read while its clock misbehaves, write enable low or not: measured on an ECP5 (ECP5-white-rabbit, 2026-12-29: 959 wrong words with short pulses
    // on the read clock, none with the read port disabled), and UG473 p. 12, as quoted there, says so of the 7 series. Resetting the transmitters stops the word clock, nobody knows how. The three sine
    // tables of a lane come with the bitstream and nothing writes them again. So the reads stop 16 clocks before the reset goes out, and begin again 1024 clocks after everything is well.
    // A clock that fails without a reset from here gives no such notice: load the FPGA again then.
    wire go_cfg, go;                        // go: in the word clock. It wakes as 0
    generate if (GATE) begin : g_gate
        reg [15:0] d0 = 16'd0, d2 = 16'd0;
        reg [10:0] calm = 11'd0;
        reg        r_go = 1'b0;
        wire       bad_s;                   // on a line of its own: Vivado refuses a list in which only some have a value (Synth 8-1577)
        wire       busy = r_reset[0] | r_reset[2] | d0[15] | d2[15] | bad_s;
        cdc_sync u_bad (.clk(cfg_clk), .d(clk_bad), .q(bad_s));
        always @(posedge cfg_clk) begin
            d0   <= {d0[14:0], r_reset[0]};
            d2   <= {d2[14:0], r_reset[2]};
            calm <= busy ? 11'd0 : calm[10] ? calm : calm + 11'd1;
            r_go <= calm[10] && !busy;
        end
        assign gt_reset = {d2[15], r_reset[1], d0[15]};
        assign go_cfg = r_go;
        cdc_sync u_go (.clk(clk), .d(r_go), .q(go));
    end else begin : g_open
        assign gt_reset = r_reset;
        assign go_cfg = 1'b1;
        assign go = 1'b1;
    end endgenerate

    // ---- lanes
    wire [31:0] lq [0:1];                   // LANES = 1 leaves the second out: it reads 0 and must not send
    genvar g;
    generate for (g = 0; g < 2; g = g + 1) begin : g_lane if (g < LANES) begin : g_on
        wire absent;
        cdc_sync u_abs (.clk(cfg_clk), .d(mod_abs[g]), .q(absent));
        wire ok_s;
        cdc_sync u_ok (.clk(cfg_clk), .d(gt_ok[g]), .q(ok_s));
        re_lane #(.W(W), .RXW(RXW), .WPC(WPC), .NCHIP(NCHIP), .IFP(IFP), .CODE_AW(CODE_AW), .CAP_AW(CAP_AW), .FIFO_AW(FIFO_AW), .TABLE(TABLE), .CFG_HZ(CFG_HZ), .HOLD(HOLD),
                  .QMIN(125 * WPC / 4), .STAT_LOG2(STAT_LOG2), .SWING(SWING)) u_lane (
            .cfg_clk(cfg_clk), .cfg_rst(!cfg_rstn), .wr(wr && wa[15:8] == 8'd1 + g), .rd(rd_done && ra[15:8] == 8'd1 + g), .waddr(wa[7:0]), .raddr(ra[7:0]), .wdata(wd), .rdata(lq[g]),
            .fed(left != 16'd0), .gt_ok(ok_s && go_cfg), .present(!absent), .gt_ctrl(gt_ctrl[23*g +: 23]),
            .clk(clk), .go(go), .count(count), .code_idx(code_idx), .lo_idx(lo_idx), .if_phase(if_phase), .beat(count[5]), .txdata(txdata[W*g +: W]), .rxdata(rxdata[RXW*g +: RXW]), .tx_dis(tx_dis[g]));
    end else begin : g_off
        assign lq[g] = 32'd0; assign gt_ctrl[23*g +: 23] = 23'd0; assign txdata[W*g +: W] = {W{1'b0}}; assign tx_dis[g] = 1'b1;
    end end endgenerate

    always @(posedge cfg_clk) case (ra[15:8])
        8'd0: case (ra[7:0])
            8'h00: rq <= 32'h52425445;
            8'h04: rq <= {8'd3, RXCODE[3:0], BOARD[3:0], WPC[3:0], IFP[3:0], W[7:0]};
            8'h08: rq <= {29'd0, r_reset};
            8'h0C: rq <= {16'd0, gts};
            8'h10: rq <= {16'd0, left};
            8'h14: rq <= count_s[31:0];
            8'h18: rq <= {24'd0, count_hi};
            8'h1C: rq <= freq;
            8'h20: rq <= 32'd1 << FREQ_LOG2;
            8'h24: rq <= CFG_HZ;
            8'h28: rq <= {21'd0, r_side[5:3], 5'd0, r_side[2:0]};
            8'h30: rq <= stamp_s[31:0];
            8'h34: rq <= {24'd0, stamp_hi};
            8'h38: rq <= {16'd0, stamp_s[55:40]};
            8'h2C: rq <= {18'd0, side_s[11:6], 2'd0, side_s[5:0]};
            default: rq <= 32'd0;
        endcase
        8'd1: rq <= lq[0];
        8'd2: rq <= lq[1];
        default: rq <= 32'd0;
    endcase
endmodule
`default_nettype wire
