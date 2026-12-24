// re_guard.v - the last word on TX_DISABLE, on the register clock, so that it still works when the transceiver's clock has stopped.
// It allows sending only while: software asked for it and keeps the watchdog fed; the slot's times obey H9; the word clock runs; the transceiver is ready;
// 50 ms have passed since the module was seen (H7); and no single transmission has lasted longer than low_max. A transmission that is too long latches `trip`.
`default_nettype none
module re_guard #(
    parameter integer CLK_HZ = 125000000,
    parameter integer QMIN   = 250,         // words in 1 us: H9's shortest quiet time
    parameter integer HOLD   = CLK_HZ / 20  // 50 ms
) (
    input  wire        clk,
    input  wire        want,                // software: this lane may send
    input  wire        clear,               // software: forget the trip
    input  wire        fed,                 // the watchdog, shared by both lanes
    input  wire        gt_ok,
    input  wire        present,             // MOD_ABS is low, or the board cannot see it
    input  wire        beat,                // toggles every 32 words
    input  wire [15:0] slot_len, t_fall, t_code, t_stop, t_rise, t_lo,
    input  wire [15:0] low_max,             // longest transmission, in units of 16 clk
    input  wire        tx_dis_word,         // from re_slots
    output wire        tx_dis_pin,          // 1 = the module must not send
    output reg         allow = 1'b0,
    output reg         trip = 1'b0,
    output wire [7:0]  status
);
    wire       beat_s, dis_s;
    reg        beat_d = 1'b0, alive = 1'b0, cfg_ok = 1'b0;
    reg [7:0]  quiet = 8'd0;
    reg [31:0] seen = 32'd0;
    reg [19:0] low = 20'd0;
    reg        off = 1'b1;                  // resting state: do not send
    wire       settled = (seen >= HOLD);
    cdc_sync u_b (.clk(clk), .d(beat), .q(beat_s));
    cdc_sync u_d (.clk(clk), .d(tx_dis_pin), .q(dis_s));

    always @(posedge clk) begin
        beat_d <= beat_s;
        if (beat_s ^ beat_d) begin quiet <= 8'd0; alive <= 1'b1; end
        else if (&quiet) alive <= 1'b0;
        else quiet <= quiet + 8'd1;

        if (!present) seen <= 32'd0; else if (!settled) seen <= seen + 32'd1;

        cfg_ok <= (t_fall >= QMIN) && (t_code >= t_fall) && (t_stop > t_code) && ({1'b0, t_rise} >= {1'b0, t_stop} + QMIN)
                  && ({1'b0, t_lo} >= {1'b0, t_rise} + QMIN) && (slot_len > t_lo);

        if (dis_s) low <= 20'd0; else if (!(&low)) low <= low + 20'd1;
        if (clear && !want) trip <= 1'b0;                  // only with the request withdrawn
        else if (low[19:4] >= low_max) trip <= 1'b1;

        allow <= want && fed && alive && cfg_ok && gt_ok && settled && present && !trip;
        off   <= !(want && fed && alive && cfg_ok && gt_ok && settled && present && !trip);
    end
    assign tx_dis_pin = tx_dis_word | off;                 // one of the two is steady whenever the other moves
    assign status = {trip, present, settled, gt_ok, cfg_ok, alive, allow, dis_s};
endmodule
`default_nettype wire
