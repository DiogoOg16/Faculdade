module adder_module#(
    parameter integer RELIABILITY = 95
)(
    input logic a[7 : 0],
    input logic b[7 : 0],
    output logic c[7 : 0]
)




always_comb begin : 
    if($urandom_range(1,100) <= RELIABILITY)
        c = a + b;
    else 
        c =  a + b + 1;
    end

endmodule
