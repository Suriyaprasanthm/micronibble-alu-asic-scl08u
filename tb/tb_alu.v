`timescale 1ns/1ps

module tb_alu;
    reg clk = 0;
    reg [3:0] data_in = 0;
    reg load_a = 0, load_b = 0, load_op = 0;
    wire [3:0] result;

    integer a, b, op, seq, idx, value;
    integer total = 0, passed = 0, failed = 0;
    integer priority_total = 0, priority_passed = 0, priority_failed = 0;
    reg [3:0] expected;
    reg [3:0] saved_a, saved_b, saved_op;
    reg [2:0] control;

    alu dut (
        .clk(clk), .data_in(data_in),
        .load_a(load_a), .load_b(load_b),
        .load_op(load_op), .result(result)
    );

    always #5 clk = ~clk;

    task load_value;
        input [3:0] v;
        input [2:0] c;
        begin
            @(negedge clk);
            data_in = v;
            {load_a, load_b, load_op} = c;
            @(negedge clk);
            {load_a, load_b, load_op} = 3'b000;
            #1;
        end
    endtask

    task simultaneous_load;
        input [3:0] v;
        input [2:0] c;
        begin
            @(negedge clk);
            data_in = v;
            {load_a, load_b, load_op} = c;
            @(negedge clk);
            {load_a, load_b, load_op} = 3'b000;
            #1;
        end
    endtask

    function [3:0] reference;
        input [3:0] x, y, opcode;
        begin
            case (opcode)
                4'h0: reference = x & y;
                4'h1: reference = x | y;
                4'h2: reference = x ^ y;
                4'h3: reference = ~x;
                4'h4: reference = ~(x & y);
                4'h5: reference = ~(x | y);
                4'h6: reference = x + y;
                4'h7: reference = x - y;
                4'h8: reference = x + 4'd1;
                4'h9: reference = x - 4'd1;
                4'hA: reference = {x[2:0], x[3]};
                4'hB: reference = {x[0], x[3:1]};
                4'hC: reference = x << 1;
                4'hD: reference = x >> 1;
                4'hE: reference = ~(x ^ y);
                4'hF: reference = x & ~y;
                default: reference = 4'h0;
            endcase
        end
    endfunction

    // Sequence entries: A=0, B=1, OP=2.
    task run_sequence;
        input integer av, bv, ov, order;
        reg [3:0] exp_result;
        integer n;
        begin
            for (n = 0; n < 3; n = n + 1) begin
                case (order * 3 + n)
                    0: load_value(av, 3'b100); // A-B-OP
                    1: load_value(bv, 3'b010);
                    2: load_value(ov, 3'b001);

                    3: load_value(av, 3'b100); // A-OP-B
                    4: load_value(ov, 3'b001);
                    5: load_value(bv, 3'b010);

                    6: load_value(bv, 3'b010); // B-A-OP
                    7: load_value(av, 3'b100);
                    8: load_value(ov, 3'b001);

                    9:  load_value(bv, 3'b010); // B-OP-A
                    10: load_value(ov, 3'b001);
                    11: load_value(av, 3'b100);

                    12: load_value(ov, 3'b001); // OP-A-B
                    13: load_value(av, 3'b100);
                    14: load_value(bv, 3'b010);

                    15: load_value(ov, 3'b001); // OP-B-A
                    16: load_value(bv, 3'b010);
                    17: load_value(av, 3'b100);
                endcase
            end

            exp_result = reference(av, bv, ov);
            #1;
            total = total + 1;
            if (result === exp_result)
                passed = passed + 1;
            else begin
                failed = failed + 1;
                $display("FAIL ORDER=%0d A=%h B=%h OP=%h EXP=%h GOT=%h",
                         order + 1, av, bv, ov, exp_result, result);
            end
        end
    endtask

    task check_priority;
        input [3:0] av, bv, ov, new_value;
        input [2:0] controls;
        input [3:0] expected_a, expected_b, expected_op;
        reg [3:0] exp_result;
        begin
            // Establish known stored values first.
            load_value(av, 3'b100);
            load_value(bv, 3'b010);
            load_value(ov, 3'b001);

            // Simultaneous controls must follow A > B > OP.
            simultaneous_load(new_value, controls);
            exp_result = reference(expected_a, expected_b, expected_op);
            priority_total = priority_total + 1;

            if (result === exp_result)
                priority_passed = priority_passed + 1;
            else begin
                priority_failed = priority_failed + 1;
                $display("PRIORITY FAIL CTRL=%b DATA=%h EXP=%h GOT=%h",
                         controls, new_value, exp_result, result);
            end
        end
    endtask

    initial begin
        $dumpfile("alu_load_order.vcd");
        $dumpvars(0, clk, data_in, load_a, load_b, load_op, result);

        $display("ALU LOAD-ORDER TEST STARTED");

        // Exhaustive permutations: 4096 combinations x 6 orders.
        for (a = 0; a < 16; a = a + 1)
            for (b = 0; b < 16; b = b + 1)
                for (op = 0; op < 16; op = op + 1)
                    for (seq = 0; seq < 6; seq = seq + 1)
                        run_sequence(a, b, op, seq);

        $display("LOAD ORDER: TOTAL=%0d PASS=%0d FAIL=%0d",
                 total, passed, failed);

        // Verify every nonempty simultaneous-control combination.
        // Priority expected: A > B > OP.
        for (value = 0; value < 16; value = value + 1) begin
            check_priority(4'h2, 4'h5, 4'h6, value,
                           3'b110, value[3:0], 4'h5, 4'h6);
            check_priority(4'h2, 4'h5, 4'h6, value,
                           3'b101, value[3:0], 4'h5, 4'h6);
            check_priority(4'h2, 4'h5, 4'h6, value,
                           3'b011, 4'h2, value[3:0], 4'h6);
            check_priority(4'h2, 4'h5, 4'h6, value,
                           3'b111, value[3:0], 4'h5, 4'h6);
        end

        $display("SIMULTANEOUS: TOTAL=%0d PASS=%0d FAIL=%0d",
                 priority_total, priority_passed, priority_failed);

        $display("========================================");
        $display("OVERALL TOTAL : %0d", total + priority_total);
        $display("OVERALL PASS  : %0d", passed + priority_passed);
        $display("OVERALL FAIL  : %0d", failed + priority_failed);

        if (failed == 0 && priority_failed == 0 &&
            total == 24576 && priority_total == 64)
            $display("FINAL STATUS  : ALL TESTS PASSED");
        else
            $display("FINAL STATUS  : FAILURES FOUND");

        $display("========================================");
        #10;
        $finish;
    end
endmodule
