`timescale 1ns/1ps
// a strict master: valid held until ready is seen at an edge; the answer must not come before; ready for it always, late, or at random
module tb;
  reg c=0; always #4 c=~c; reg rstn=0; reg [15:0] aa=0, ra=0; reg av=0,wv=0,arv=0,br=0,rr=0; reg [31:0] wd=0; wire ar_,wr_,bv,arr,rv; wire [31:0] rd; wire we,re; wire [15:0] wa,rda; wire [31:0] wdo;
  reg [31:0] mem[0:255]; reg [31:0] q[0:3];
  axil_regs d(.clk(c),.rstn(rstn),.s_axi_awaddr(aa),.s_axi_awvalid(av),.s_axi_awready(ar_),.s_axi_wdata(wd),.s_axi_wvalid(wv),.s_axi_wready(wr_),.s_axi_bresp(),.s_axi_bvalid(bv),.s_axi_bready(br),
    .s_axi_araddr(ra),.s_axi_arvalid(arv),.s_axi_arready(arr),.s_axi_rdata(rd),.s_axi_rresp(),.s_axi_rvalid(rv),.s_axi_rready(rr),.wr_en(we),.wr_addr(wa),.wr_data(wdo),.rd_en(re),.rd_done(),.rd_addr(rda),.rd_data(q[2]));
  integer nw=0, nb=0, naw=0, nww=0, bad=0, k, mode, n; reg awd, wdn;
  always @(posedge c) begin q[0]<=mem[rda[7:0]]; q[1]<=q[0]; q[2]<=q[1]; if(we) begin mem[wa[7:0]]<=wdo; nw=nw+1; end
    if (bv&&br) begin if (nb>=naw || nb>=nww) begin bad=bad+1; end nb=nb+1; end if(av&&ar_) naw=naw+1; if(wv&&wr_) nww=nww+1; end
  initial begin repeat(4) @(posedge c); #1 rstn=1;
    for (mode=0; mode<4; mode=mode+1) for (k=0;k<200;k=k+1) begin
      @(posedge c) #1; aa=k; wd=k*32'h01010101+mode; av=1; wv=(mode!=2); br=(mode==0||mode==2); awd=0; wdn=0; n=0;
      while (!(awd&&wdn)) begin if(!ar_ && !wr_) ; @(posedge c); if (av&&ar_) awd=1; if (wv&&wr_) wdn=1; #1 if(awd) av=0; if(wdn) wv=0; else if (n>2) wv=1; n=n+1; if(n>60) begin $display("FAIL write hangs, mode %0d",mode); $finish; end end
      if (mode==1) br=1; if (mode==3) begin repeat($random & 3) @(posedge c); #1 br=1; end
      n=0; while (nb!=naw) begin @(posedge c) #1; n=n+1; if(n>60) begin $display("FAIL no answer, mode %0d",mode); $finish; end end
      if (mode==3) br=0;
      ra=k; arv=1; rr=1; n=0; begin:x forever begin @(posedge c); if(arr) begin #1 arv=0; disable x; end #1 n=n+1; if(n>60) begin $display("FAIL read hangs"); $finish; end end end
      n=0; begin:y forever begin @(posedge c); if(rv) begin if(rd!==k*32'h01010101+mode) begin bad=bad+1; end disable y; end n=n+1; if(n>60) begin $display("FAIL no data"); $finish; end end end
    end
    $display("%s %0d writes, %0d strobes, %0d answers, %0d faults", (bad==0&&nw==naw&&nb==naw)?"ok":"FAIL", naw,nw,nb,bad); $finish; end
endmodule
