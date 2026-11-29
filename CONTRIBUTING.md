# Contributing

Contributions, documentation improvements, and additional verification tests are welcome.

1. Fork the repository and create a feature branch (`git checkout -b feat/my-change`).
2. Run the 24,640-vector Icarus Verilog exhaustive testbench before opening a pull request:
   ```bash
   mkdir -p /tmp/alu_sim
   iverilog -g2001 -Wall -o /tmp/alu_sim/alu.vvp rtl/alu.v tb/tb_alu.v
   cd /tmp/alu_sim && vvp alu.vvp
   ```
3. Open a pull request using the repository PR template.
