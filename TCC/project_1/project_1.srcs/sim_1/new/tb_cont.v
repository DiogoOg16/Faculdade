// top_tb.v
`timescale 1ns/1ps

module top_tb;

    // sinais
    reg         CLK100MHZ;
    wire [15:0] LED;

    // instancia do DUT
    top dut (
        .CLK100MHZ(CLK100MHZ),
        .LED(LED)
    );

    // geração de clock: 100 MHz (período = 10 ns)
    always #5 CLK100MHZ = ~CLK100MHZ;

    initial begin
        // inicialização
        CLK100MHZ = 0;

        // roda a simulação por um tempo suficiente
        // para ver o LED alternar
        #5_000_000; // 5 ms

        $stop;
    end

endmodule
