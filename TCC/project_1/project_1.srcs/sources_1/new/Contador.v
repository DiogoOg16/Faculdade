module top (
    input  wire CLK100MHZ,
    output wire LED,
    output wire dbg   // <-- novo sinal
);

    reg [25:0] counter = 0;

    always @(posedge CLK100MHZ) begin
        counter <= counter + 1;
    end

    assign LED = counter[25];
    assign dbg = counter[25]; // mesmo sinal para debug

endmodule
