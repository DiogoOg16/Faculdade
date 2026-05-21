//alterar o valor do reliable

module top(
    input wire      a[7 : 0],
    input wire      b[7 : 0],
    output wire     c1[7 : 0],
    output wire     c2[7 : 0],
    output wire     c3[7 : 0],
    output wire     acerto,
    output wire     falha
);

adder_module #(
    .RELIABILITY(95),

)adder1(
    .a(a), .b(b), .c(c1)
);

adder_module #(
    .RELIABILITY(98),

)adder2(
    .a(a), .b(b), .c(c2)
);

adder_module #(
    .RELIABILITY(99),

)adder3(
    .a(a), .b(b), .c(c3)
);

acerto =    (c1 & c2) | (c1 & c3) | (c2 & c3);
falha =     (c1 != c2) || (c1 != c3) || (c2 != c3);

endmodule;