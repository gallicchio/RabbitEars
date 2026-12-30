// re_lane.v - everything one RabbitEars module needs, behind 32 registers. cfg_clk is the register clock, clk the transceiver's word clock.
// Registers (byte offset in the lane's 256 bytes; sw/rabbit.py has the same list):
//   00 CTRL   [0] play [1] run slots [2] want to send [3] forget the trip [4] hold the pattern of [6:5] (1 quiet, 2 oscillator) whatever the slots say
//   04 GT     [4:0] swing [9:5] post [14:10] pre [16] hold the clock recovery [17] hold the equaliser [18] TX polarity [19] RX polarity [22:20] loopback
//   08 LEN    slot length          0C [15:0] t_fall [31:16] t_code     10 [15:0] t_stop [31:16] t_rise     14 [15:0] t_lo [31:16] t_rx0
//   18 [15:0] t_rx1 [31:16] t_int  1C SCHED, two bits a slot           20 [3:0] last slot [31:16] longest transmission, 16 register clocks each
//   24 SLIP   writing asks for it  28 NCO     2C CODE_INC    30 CODE_POS [9:0] chip [12:10] word; each acts when written
//   34 STATUS [7:0] guard [8] capture busy [9] capture done [10] slip pending   38 [15:0] records waiting [31:16] records lost
//   3C DATA   reading takes the next 32 bits of the record buffer
//   40 CAP    write [0] arm [1] now; read: word count's low half   44 CAPHI   48 CAPADDR   4C CAPDATA, reading steps the address
//   50 MEM    [17:16] 0 code 1 oscillator 2 chip table [15:0] address   54 MEMDATA writing steps the address
//             Patterns pass 20 bits at a time: with W = 40 the address counts halves of a word, the half that is sent first in front
// W bits a word go out, RXW samples a word come in: the same number on a transceiver, 40 and 4 on the ECP5 host, whose receiver is an ordinary input at 500 MS/s.
//   58 ONES   [31:0] ones in the last 2^20 words of the receiver    5C EDGES  bits that differ from the one before
`default_nettype none
module re_lane #(
    parameter W = 20, parameter RXW = W, parameter WPC = 8, parameter NCHIP = 1000, parameter IFP = 4, parameter CODE_AW = 13, parameter CAP_AW = 13, parameter FIFO_AW = 9,
    parameter TABLE = "ddc.mem", parameter integer CFG_HZ = 125000000, parameter integer QMIN = 250, parameter integer HOLD = CFG_HZ / 20, parameter integer STAT_LOG2 = 20, parameter integer SWING = 8
) (
    input  wire         cfg_clk, cfg_rst,
    input  wire         wr, rd,             // rd: the register at raddr has been read
    input  wire [7:0]   waddr, raddr,
    input  wire [31:0]  wdata,
    output reg  [31:0]  rdata = 32'd0,
    input  wire         fed, gt_ok, present,
    output wire [22:0]  gt_ctrl,
    // word clock
    input  wire         clk,
    input  wire         go,                 // 0: read no block RAM, the clock is about to stop (re_core.v)
    input  wire [39:0]  count,
    input  wire [CODE_AW-1:0] code_idx,
    input  wire         lo_idx,
    input  wire [4:0]   if_phase,
    input  wire         beat,
    output wire [W-1:0] txdata,
    input  wire [RXW-1:0] rxdata,
    output wire         tx_dis              // 1 = the module must not send
);
    // ---- registers
    reg  [6:0]  r_ctrl = 7'd0;
    reg  [22:0] r_gt = {3'd0, 2'b00, 2'b11, 1'b0, 10'd0, SWING[4:0]};
    reg  [15:0] r_len = 16'd0, t_fall = 0, t_code = 0, t_stop = 0, t_rise = 0, t_lo = 0, t_rx0 = 0, t_rx1 = 0, t_int = 16'd1, low_max = 16'd0;
    reg  [31:0] r_sched = 32'd0, r_nco = 32'd0, r_cinc = 32'd0;
    reg  [3:0]  r_last = 4'd0;
    reg  [19:0] r_slip = 20'd0;
    reg  [12:0] r_pos = 13'd0;
    reg  [15:0] r_cap = 16'd0;
    reg  [17:0] r_mem = 18'd0;
    reg         p_slip = 0, p_nco = 0, p_cinc = 0, p_pos = 0, p_arm = 0, p_now = 0, we_code = 0, we_lo = 0, we_chip = 0;
    reg  [15:0] m_addr = 16'd0;
    reg  [31:0] m_data = 32'd0;
    reg  [19:0] m_low = 20'd0;
    localparam TWO = (W > 20);              // two halves a word
    assign gt_ctrl = r_gt;
    always @(posedge cfg_clk) begin
        {p_slip, p_nco, p_cinc, p_pos, p_arm, p_now, we_code, we_lo, we_chip} <= 9'd0;
        if (rd && raddr == 8'h4C) r_cap <= r_cap + 1'b1;
        if (wr) case (waddr)
            8'h00: r_ctrl <= wdata[6:0];
            8'h04: r_gt <= wdata[22:0];
            8'h08: r_len <= wdata[15:0];
            8'h0C: {t_code, t_fall} <= wdata;
            8'h10: {t_rise, t_stop} <= wdata;
            8'h14: {t_rx0, t_lo} <= wdata;
            8'h18: {t_int, t_rx1} <= wdata;
            8'h1C: r_sched <= wdata;
            8'h20: begin r_last <= wdata[3:0]; low_max <= wdata[31:16]; end
            8'h24: begin r_slip <= wdata[19:0]; p_slip <= 1'b1; end
            8'h28: begin r_nco <= wdata; p_nco <= 1'b1; end
            8'h2C: begin r_cinc <= wdata; p_cinc <= 1'b1; end
            8'h30: begin r_pos <= wdata[12:0]; p_pos <= 1'b1; end
            8'h40: begin p_arm <= wdata[0]; p_now <= wdata[1]; end
            8'h48: r_cap <= wdata[15:0];
            8'h50: r_mem <= wdata[17:0];
            8'h54: begin
                m_addr <= (TWO && !r_mem[17]) ? {1'b0, r_mem[15:1]} : r_mem[15:0]; m_data <= wdata; r_mem[15:0] <= r_mem[15:0] + 16'd1;
                if (!r_mem[0]) m_low <= wdata[19:0];
                we_code <= r_mem[17:16] == 2'd0 && (!TWO || r_mem[0]); we_lo <= r_mem[17:16] == 2'd1 && (!TWO || r_mem[0]); we_chip <= r_mem[17:16] == 2'd2;
            end
            default: ;
        endcase
        if (cfg_rst) begin r_ctrl <= 7'd0; end
    end

    // ---- into the word clock
    wire       play, run, force_on, slip_w, nco_w, cinc_w, pos_w, arm_w, now_w, allow, allow_w;
    wire [1:0] force_mode;
    cdc_sync #(.W(5)) u_c0 (.clk(clk), .d({r_ctrl[6:4], r_ctrl[1:0]}), .q({force_mode, force_on, run, play}));
    cdc_sync          u_c1 (.clk(clk), .d(allow), .q(allow_w));
    cdc_pulse u_p0 (.src_clk(cfg_clk), .src_pulse(p_slip), .dst_clk(clk), .dst_pulse(slip_w));
    cdc_pulse u_p1 (.src_clk(cfg_clk), .src_pulse(p_nco),  .dst_clk(clk), .dst_pulse(nco_w));
    cdc_pulse u_p2 (.src_clk(cfg_clk), .src_pulse(p_cinc), .dst_clk(clk), .dst_pulse(cinc_w));
    cdc_pulse u_p3 (.src_clk(cfg_clk), .src_pulse(p_pos),  .dst_clk(clk), .dst_pulse(pos_w));
    cdc_pulse u_p4 (.src_clk(cfg_clk), .src_pulse(p_arm),  .dst_clk(clk), .dst_pulse(arm_w));
    cdc_pulse u_p5 (.src_clk(cfg_clk), .src_pulse(p_now),  .dst_clk(clk), .dst_pulse(now_w));

    // ---- the slots, the patterns, the guard
    wire [1:0]  mode;
    wire        tx_dis_w, rx_on, rx_first, rx_last;
    wire [3:0]  slot;
    wire [7:0]  piece, guard;
    wire [15:0] pos;
    wire zero = (code_idx == {CODE_AW{1'b0}});
    re_slots u_slots (.clk(clk), .run(run), .code_zero(zero), .allow(allow_w), .slot_len(r_len), .t_fall(t_fall), .t_code(t_code), .t_stop(t_stop), .t_rise(t_rise), .t_lo(t_lo),
        .t_rx0(t_rx0), .t_rx1(t_rx1), .t_int(t_int), .sched(r_sched), .sched_last(r_last), .slip_req(slip_w), .slip(r_slip),
        .mode(mode), .tx_dis(tx_dis_w), .rx_on(rx_on), .rx_first(rx_first), .rx_last(rx_last), .slot(slot), .pos(pos), .piece(piece));
    // a held pattern is for the bench: never the code, and TX_DISABLE stays high
    wire        dis_w = tx_dis_w | force_on;
    reg         dis_q = 1'b1;
    always @(posedge clk) dis_q <= dis_w;
    wire [W-1:0] m_word;
    re_player #(.W(W), .CODE_AW(CODE_AW), .LO_AW(1)) u_play (.clk(clk), .go(go), .en(play), .mode(force_on ? {force_mode[1], force_mode[0] & ~force_mode[1]} : mode),
        .code_idx(code_idx), .lo_idx(lo_idx), .quiet_word({(W/2){2'b01}}), .txdata(txdata),
        .cfg_clk(cfg_clk), .we_code(we_code), .we_lo(we_lo), .waddr(m_addr), .wdata(m_word));
    wire        trip;
    re_guard #(.CLK_HZ(CFG_HZ), .QMIN(QMIN), .HOLD(HOLD)) u_guard (.clk(cfg_clk), .want(r_ctrl[2]), .clear(r_ctrl[3]), .fed(fed), .gt_ok(gt_ok), .present(present), .beat(beat),
        .slot_len(r_len), .t_fall(t_fall), .t_code(t_code), .t_stop(t_stop), .t_rise(t_rise), .t_lo(t_lo), .low_max(low_max),
        .tx_dis_word(dis_q), .tx_dis_pin(tx_dis), .allow(allow), .trip(trip), .status(guard));

    // ---- the receiver
    reg [RXW-1:0] rxw = {RXW{1'b0}};
    always @(posedge clk) rxw <= rxdata;
    wire         rec_valid;
    wire [383:0] rec;
    re_rx #(.W(RXW), .WPC(WPC), .NCHIP(NCHIP), .IFP(IFP), .TABLE(TABLE)) u_rx (.clk(clk), .go(go), .rx(rxw), .if_phase(if_phase), .count(count), .on(rx_on), .first(rx_first), .last(rx_last),
        .slot(slot), .piece(piece), .ld_nco(nco_w), .ld_pos(pos_w), .ld_inc(cinc_w), .nco_inc_i(r_nco), .code_inc_i(r_cinc), .pos_chip(r_pos[9:0]), .pos_sub(r_pos[12:10]),
        .code_zero(zero), .cfg_clk(cfg_clk), .we_chip(we_chip), .waddr(m_addr), .wdata(m_data[2:0]), .rec_valid(rec_valid), .rec(rec));
    wire [31:0]      f_data;
    wire [FIFO_AW:0] f_level;
    wire [15:0]      f_lost;
    re_fifo #(.N(12), .AW(FIFO_AW)) u_fifo (.wclk(clk), .wen(rec_valid), .wdata(rec), .rclk(cfg_clk), .clear(!r_ctrl[1]), .pop(rd && raddr == 8'h3C), .rdata(f_data), .level(f_level), .lost(f_lost));
    wire         cap_busy, cap_done, cap_busy_s, cap_done_s;
    wire [39:0]  cap_at;
    wire [RXW-1:0] cap_data;
    re_capture #(.W(RXW), .AW(CAP_AW)) u_cap (.clk(clk), .arm(arm_w), .now(now_w), .start(rx_on && rx_first && piece == 8'd0), .d(rxw), .count(count),
        .busy(cap_busy), .done(cap_done), .at(cap_at), .rclk(cfg_clk), .raddr(r_cap[CAP_AW-1:0]), .rdata(cap_data));
    generate if (TWO) begin : g_two assign m_word = {m_data[W-21:0], m_low}; end else begin : g_one assign m_word = m_data[W-1:0]; end endgenerate
    cdc_sync #(.W(2)) u_s0 (.clk(cfg_clk), .d({cap_busy, cap_done}), .q({cap_busy_s, cap_done_s}));

    // ---- is the line alive, and is it balanced?
    reg [STAT_LOG2-1:0] sc = 0;
    reg [31:0] ones = 0, edges = 0, ones_q = 0, edges_q = 0;
    reg [5:0]  pc1 = 0, pc2 = 0, n1, n2;
    reg        prev = 1'b0;
    integer    b;
    always @(posedge clk) begin
        n1 = 6'd0; n2 = 6'd0;
        for (b = 0; b < RXW; b = b + 1) begin n1 = n1 + rxw[b]; n2 = n2 + (rxw[b] ^ (b == 0 ? prev : rxw[b == 0 ? 0 : b-1])); end
        pc1 <= n1; pc2 <= n2; prev <= rxw[RXW-1];
        sc <= sc + 1'b1;
        if (&sc) begin ones_q <= ones + pc1; edges_q <= edges + pc2; ones <= 0; edges <= 0; end
        else begin ones <= ones + pc1; edges <= edges + pc2; end
    end
    wire [31:0] ones_s, edges_s;
    cdc_snapshot #(.W(64)) u_sn (.src_clk(clk), .src_d({ones_q, edges_q}), .dst_clk(cfg_clk), .dst_q({ones_s, edges_s}));

    // ---- reading
    always @(posedge cfg_clk) case (raddr)
        8'h00: rdata <= {25'd0, r_ctrl};
        8'h04: rdata <= {9'd0, r_gt};
        8'h08: rdata <= {16'd0, r_len};
        8'h0C: rdata <= {t_code, t_fall};
        8'h10: rdata <= {t_rise, t_stop};
        8'h14: rdata <= {t_rx0, t_lo};
        8'h18: rdata <= {t_int, t_rx1};
        8'h1C: rdata <= r_sched;
        8'h20: rdata <= {low_max, 12'd0, r_last};
        8'h28: rdata <= r_nco;
        8'h2C: rdata <= r_cinc;
        8'h30: rdata <= {19'd0, r_pos};
        8'h34: rdata <= {22'd0, cap_done_s, cap_busy_s, guard};
        8'h38: rdata <= {f_lost, {(15-FIFO_AW){1'b0}}, f_level};
        8'h3C: rdata <= f_data;
        8'h40: rdata <= cap_at[31:0];
        8'h44: rdata <= {24'd0, cap_at[39:32]};
        8'h4C: rdata <= {{(32-RXW){1'b0}}, cap_data};
        8'h58: rdata <= ones_s;
        8'h5C: rdata <= edges_s;
        default: rdata <= 32'd0;
    endcase
endmodule
`default_nettype wire
