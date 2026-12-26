// tb_split.v - axil_split.v before two axil_regs.v: a master that offers its next address while the last answer is still open, and takes answers late, at random.
// Every write must arrive once, in the right half, in order; every read must bring the word of its own half.   iverilog, see gateware/README.md
`timescale 1ns/1ps
module tb;
    localparam N = 3000;
    reg clk = 0, rstn = 0; always #4 clk = ~clk;
    reg [15:0] awaddr = 0, araddr = 0; reg [31:0] wdata = 0; reg awvalid = 0, bready = 0, arvalid = 0, rready = 0;
    wire awready, wready, bvalid, arready, rvalid; wire [31:0] rdata;
    wire [1:0] kaw, kw, kar, kawr, kwr, kb, karr, kr, en; wire [63:0] kd; wire [15:0] wa [0:1], ra [0:1]; wire [31:0] wd [0:1]; reg [31:0] q [0:1];
    axil_split d (.clk(clk), .rstn(rstn), .awsel(awaddr[15]), .awvalid(awvalid), .wvalid(awvalid), .bready(bready), .arsel(araddr[15]), .arvalid(arvalid), .rready(rready),
        .awready(awready), .wready(wready), .bvalid(bvalid), .arready(arready), .rvalid(rvalid), .rdata(rdata),
        .s_awvalid(kaw), .s_wvalid(kw), .s_arvalid(kar), .s_awready(kawr), .s_wready(kwr), .s_bvalid(kb), .s_arready(karr), .s_rvalid(kr), .s_rdata(kd));
    genvar g; generate for (g = 0; g < 2; g = g + 1) begin : k
        axil_regs #(.AW(16)) u (.clk(clk), .rstn(rstn), .s_axi_awaddr({1'b0, awaddr[14:0]}), .s_axi_awvalid(kaw[g]), .s_axi_awready(kawr[g]), .s_axi_wdata(wdata), .s_axi_wvalid(kw[g]), .s_axi_wready(kwr[g]),
            .s_axi_bresp(), .s_axi_bvalid(kb[g]), .s_axi_bready(bready), .s_axi_araddr({1'b0, araddr[14:0]}), .s_axi_arvalid(kar[g]), .s_axi_arready(karr[g]),
            .s_axi_rdata(kd[32*g +: 32]), .s_axi_rresp(), .s_axi_rvalid(kr[g]), .s_axi_rready(rready),
            .wr_en(en[g]), .wr_addr(wa[g]), .wr_data(wd[g]), .rd_en(), .rd_done(), .rd_addr(ra[g]), .rd_data(q[g]));
        always @(posedge clk) q[g] <= {g[0] ? 16'hB000 : 16'hA000, ra[g]};
    end endgenerate
    reg [47:0] sent [0:N-1]; reg [15:0] asked [0:N-1];
    integer nw = 0, got = 0, nb = 0, nr = 0, na = 0, wrong = 0, seed = 3, both = 0;
    always @(posedge clk) begin                                  // what arrives
        if (en == 2'b11 || kb == 2'b11 || kr == 2'b11) both = both + 1;
        if (|en) begin
            if ({en[1], wa[en[1]][14:0], wd[en[1]]} !== sent[got]) wrong = wrong + 1;
            got = got + 1;
        end
        if (bvalid && bready) nb = nb + 1;
        if (rvalid && rready) begin if (rdata !== {asked[na][15] ? 16'hB000 : 16'hA000, 1'b0, asked[na][14:0]}) wrong = wrong + 1; na = na + 1; end
    end
    always @(posedge clk) if (rstn) begin
        bready <= #0.1 $urandom(seed) % 3 != 0; rready <= #0.1 $urandom(seed) % 3 != 0;
        if ((!awvalid || awready) && nw <= N) begin
            if (nw < N && $urandom(seed) % 4 != 0) begin awaddr <= #0.1 $urandom(seed); wdata <= #0.1 $urandom(seed); awvalid <= #0.1 1; #0.2 sent[nw] = {awaddr, wdata}; nw = nw + 1; end
            else awvalid <= #0.1 0;
        end
    end
    always @(posedge clk) if (rstn) begin
        if (!arvalid || arready) begin
            if (nr < N && $urandom(seed) % 4 != 0) begin araddr <= #0.1 $urandom(seed); arvalid <= #0.1 1; #0.2 asked[nr] = araddr; nr = nr + 1; end
            else arvalid <= #0.1 0;
        end
    end
    initial begin
        #100 rstn = 1;
        #(8 * 20 * N);
        $display("%s %0d writes sent, %0d arrived, %0d answered; %0d reads, %0d answered; %0d wrong, both halves at once %0d", (wrong || both || got != N || nb != N || na != N) ? "FAIL" : "ok  ", nw, got, nb, nr, na, wrong, both);
        $finish;
    end
endmodule
