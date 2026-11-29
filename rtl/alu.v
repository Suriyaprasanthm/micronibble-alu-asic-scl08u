`timescale 1ns/1ps

module alu (
    input  wire       clk,
    input  wire [3:0] data_in,
    input  wire       load_a,
    input  wire       load_b,
    input  wire       load_op,
    output reg  [3:0] result
);

    reg [3:0] operand_a;
    reg [3:0] operand_b;
    reg [3:0] opcode;

    // Preserve original register loading priority.
    always @(posedge clk) begin
        if (load_a)
            operand_a <= data_in;
        else if (load_b)
            operand_b <= data_in;
        else if (load_op)
            opcode <= data_in;
    end

    wire is_add = (opcode == 4'h6);
    wire is_sub = (opcode == 4'h7);
    wire is_inc = (opcode == 4'h8);
    wire is_dec = (opcode == 4'h9);

    wire arithmetic_op = is_add | is_sub | is_inc | is_dec;

    wire [3:0] arithmetic_b =
        ({4{is_add}} & operand_b) |
        ({4{is_sub}} & ~operand_b) |
        ({4{is_dec}} & 4'hF);

    wire arithmetic_cin = is_sub | is_inc;
    wire [3:0] arithmetic_result =
        operand_a + arithmetic_b + arithmetic_cin;

    // Share common Boolean functions.
    wire [3:0] xor_ab = operand_a ^ operand_b;
    wire [3:0] and_ab = operand_a & operand_b;
    wire [3:0] or_ab  = operand_a | operand_b;

    always @* begin
        case (opcode)
            4'h0: result = and_ab;
            4'h1: result = or_ab;
            4'h2: result = xor_ab;
            4'h3: result = ~operand_a;
            4'h4: result = ~and_ab;
            4'h5: result = ~or_ab;

            4'h6, 4'h7, 4'h8, 4'h9:
                  result = arithmetic_result;

            4'hA: result = {operand_a[2:0], operand_a[3]};
            4'hB: result = {operand_a[0], operand_a[3:1]};
            4'hC: result = {operand_a[2:0], 1'b0};
            4'hD: result = {1'b0, operand_a[3:1]};

            4'hE: result = ~xor_ab;
            4'hF: result = operand_a & ~operand_b;

            default: result = 4'b0000;
        endcase
    end

endmodule
