// re_slots.v - who sends when, for one module: the pattern to play, TX_DISABLE and the receiver's window, slot by slot.
//
// A transmit slot, in words from its start (docs/HOST_REQUIREMENTS.md, H9):
//    0 ... t_fall ... t_code ........... t_stop ... t_rise ... t_lo ........ slot_len
//    quiet pattern    |  coded carrier  |  quiet pattern      | local oscillator, and the receiver may listen
//          TX_DISABLE low ------------------------------|
// In every other slot the local oscillator plays and TX_DISABLE is high; a receive slot also opens the correlators from t_rx0 to t_rx1, in pieces of t_int.
// The guard (re_guard.v) may take back its permission at any moment: then TX_DISABLE rises at once and the quiet pattern plays until t_lo.
`default_nettype none
module re_slots (
    input  wire        clk,
    input  wire        run,                 // low: listen only, all counters at rest
    input  wire        code_zero,           // the code's word 0: the first slot begins there, so that a slot's place says the code's place
    input  wire        allow,               // the guard's permission
    input  wire [15:0] slot_len, t_fall, t_code, t_stop, t_rise, t_lo, t_rx0, t_rx1, t_int,
    input  wire [31:0] sched,               // two bits a slot, slot 0 in the lowest: 1 transmit, 2 receive, 0 nothing
    input  wire [3:0]  sched_last,
    input  wire        slip_req,            // one pulse: move the slots once, by slip words: later at the next boundary, earlier at the next receive slot
    input  wire signed [19:0] slip,         // (a transmit slot is never cut short; keep an earlier move well under t_rx0)
    output reg  [1:0]  mode = 2'd2,         // 1 quiet, 2 local oscillator, 3 code
    output reg         tx_dis = 1'b1,
    output reg         rx_on = 1'b0,        // words that count
    output reg         rx_first = 1'b0,     // first and last word of a piece
    output reg         rx_last = 1'b0,
    output reg  [3:0]  slot = 4'd0,
    output reg  [15:0] pos = 16'd0,
    output reg  [7:0]  piece = 8'd0
);
    localparam QUIET = 2'd1, LO = 2'd2, CODE = 2'd3;
    reg         waiting = 1'b0;
    reg  [19:0] left = 20'd0;
    reg         want = 1'b0;
    reg  [15:0] ip = 16'd0;
    reg  [1:0]  role = 2'd0;
    reg         begun = 1'b0;
    reg         spoilt = 1'b0;              // permission was lost inside this slot: do not resume in its middle
    wire        last = (pos == slot_len - 16'd1);
    wire [19:0] early = -slip;
    wire [3:0]  nslot = (slot == sched_last) ? 4'd0 : slot + 4'd1;

    always @(posedge clk) begin
        if (slip_req) want <= 1'b1;
        if (!run) begin
            pos <= 16'd0; slot <= 4'd0; waiting <= 1'b0; want <= 1'b0; role <= sched[1:0]; spoilt <= 1'b0; begun <= 1'b0;
        end else if (!begun) begun <= code_zero;
        else if (waiting) begin
            left <= left - 20'd1;
            if (left == 20'd1) waiting <= 1'b0;
        end else if (last) begin
            pos <= 16'd0; slot <= nslot; role <= sched[{nslot, 1'b0} +: 2]; spoilt <= 1'b0;
            if (want && slip > 20'sd0) begin waiting <= 1'b1; left <= slip; want <= slip_req; end
            else if (want && slip < 20'sd0 && sched[{nslot, 1'b0} +: 2] == 2'd2) begin pos <= early[15:0]; want <= slip_req; end
        end else begin
            pos <= pos + 16'd1;
            if (!allow) spoilt <= 1'b1;
        end
    end

    wire on   = run && begun && !waiting;
    wire send = on && role == 2'd1;
    wire ok   = allow && !spoilt;
    always @(posedge clk) begin
        mode   <= (send && pos < t_lo) ? ((ok && pos >= t_code && pos < t_stop) ? CODE : QUIET) : LO;
        tx_dis <= !(send && ok && pos >= t_fall && pos < t_rise);
    end

    // the receiver's pieces. A window as long as the slot (listening) never closes: the count of pieces begins again with the slot all the same
    reg  end_q = 1'b0;
    wire win = on && role == 2'd2 && pos >= t_rx0 && pos < t_rx1;
    always @(posedge clk) begin
        rx_on    <= win;
        rx_first <= win && (ip == 16'd0);
        rx_last  <= win && (ip == t_int - 16'd1 || pos == t_rx1 - 16'd1 || last);
        end_q    <= last;
        if (!win) begin ip <= 16'd0; piece <= 8'd0; end
        else begin
            ip <= (ip == t_int - 16'd1 || last) ? 16'd0 : ip + 16'd1;
            if (rx_last && rx_on) piece <= end_q ? 8'd0 : piece + 8'd1;
        end
    end
endmodule
`default_nettype wire
