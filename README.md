# MicroNibble ALU (`MN-4` — SCL `OS0036`)

[![CI](https://github.com/Suriyaprasanthm/micronibble-alu-asic-scl08u/actions/workflows/rtl-sim.yml/badge.svg)](https://github.com/Suriyaprasanthm/micronibble-alu-asic-scl08u/actions/workflows/rtl-sim.yml)
![Technology](https://img.shields.io/badge/Foundry-SCL%200.8%C2%B5m%20CP8D-1b365d)
![Die Size](https://img.shields.io/badge/Die%20Size-2mm%20%C3%97%202mm%20(16--Pin%20DIP)-0f766e)
![DRC](https://img.shields.io/badge/KLayout%20DRC-0%20Violations-16a34a)
![LVS](https://img.shields.io/badge/KLayout%20LVS-Clean%20Match-16a34a)
![Simulation](https://img.shields.io/badge/Exhaustive%20Sim-24%2C640%2F24%2C640%20PASS-16a34a)
![STA](https://img.shields.io/badge/STA%20(10%20MHz)-Setup%20%2B94.17ns%20%7C%20Hold%20%2B3.14ns-2563eb)
![License](https://img.shields.io/badge/License-MIT-blue)

A **4-bit Register-Loaded Combinational Arithmetic Logic Unit ASIC** (`alu`) implementing **16 opcodes** over a shared 4-bit input bus (`data_in[3:0]`) with deterministic load-priority arbitration (`load_a > load_b > load_op`), implemented from Verilog RTL to 16-pad tape-out GDSII on the **Semi-Conductor Laboratory (SCL) 0.8 µm CMOS Open-Source Digital PDK (`open_source_scl_cp8d`)**.

---

## Key Highlights

- **Shared-Bus Pin-Efficient Interface**: Uses just `6` Verilog ports (`clk`, `data_in[3:0]`, `load_a`, `load_b`, `load_op`, `result[3:0]`), fitting cleanly into a standard **16-pin (`2 mm × 2 mm`) SCL pad frame** (`12` I/O signal pads + `2× PVDD01` + `2× PVSS01`).
- **16-Operation Instruction Set (`opcode[3:0]`)**:
  - **8 Logic**: `AND`, `OR`, `XOR`, `NOT A`, `NAND`, `NOR`, `XNOR`, `BIC (A & ~B)` (sharing common `and_ab`, `or_ab`, `xor_ab` logic terms).
  - **4 Arithmetic (mod-16)**: `ADD`, `SUB`, `INC`, `DEC` (sharing one `operand_a + arithmetic_b + arithmetic_cin` adder).
  - **4 Rotate / Logical Shift**: `ROL`, `ROR`, `SHL`, `SHR`.
- **Priority Load Arbitration & Live Output**: On `posedge clk`, at most one register updates (`load_a > load_b > load_op`); `result[3:0]` updates combinationally whenever `operand_a`, `operand_b`, or `opcode` changes.
- **Exhaustive Post-Layout & Physical Verification (`OS0036`)**:
  - **Core**: `161` logic cells (`12` `DFFL11` flip-flops), `489` filler cells, `CORE_AREA 1170 × 1170 µm`.
  - **Timing (`10 MHz`)**: Setup Slack **`+94.17 ns`** (critical reg-to-reg path `5.52 ns`), Hold Slack **`+3.14 ns`**, WNS/TNS **`0.00 ns`**.
  - **Exhaustive Testbench**: **`24,640 / 24,640` tests PASSED** (`24,576` load-order permutations across all `A × B × opcode` combinations + `64` simultaneous-load priority checks, `0` failures) on both RTL and post-layout gate-level netlist (`alu_rt_sim.v`).
  - **KLayout Physical Checks**: **`0` DRC violations** on both core (`alu_drc.txt`) and full chip (`OS0036_MicroNibble_ALU_04122026_v1_drc.txt`), and **LVS clean** (`OS0036_lvs_summary.txt` — `Congratulations! Netlists match.`).

---

## Visual Results & Layout

### 1. Full-Chip GDSII Layout (`2 mm × 2 mm`, Top Cell `OS0036`)
<p align="center">
  <img src="assets/01_chip_full_layout.png" width="48%" alt="Full Chip GDSII Layout"/>
  <img src="assets/02_core_corner_detail.png" width="48%" alt="Core & Bottom-Left OS0036 Corner Detail"/>
</p>

### 2. Architecture & 16-Pin DIP CoB Package Pinout
<p align="center">
  <img src="assets/03_alu_architecture_diagram.png" width="52%" alt="MicroNibble ALU Architecture Diagram"/>
  <img src="assets/05_package_pinout_16dip.png" width="46%" alt="Official 16-Pin DIP Package Pinout"/>
</p>

### 3. Post-Layout Gate-Level Simulation Waveform (`24,640 / 24,640` Passed)
<p align="center">
  <img src="assets/04_postlayout_waveform.png" width="96%" alt="Post-Layout Gate-Level Simulation Waveform"/>
</p>

---

## Repository Structure

```text
micronibble-alu-asic-scl08u/
├── .github/                  # GitHub Actions CI (24,640-vector Icarus simulation + MD5 check) & templates
├── assets/                   # High-resolution layout, architecture, waveform & 16-DIP pinout PNGs
├── docs/                     # Spec & User Guide (PDF), Technical Report (PDF/DOCX), Datasheet (PDF), PPTX
├── rtl/
│   └── alu.v                 # Synthesizable Verilog-2001 4-bit ALU RTL
├── tb/
│   ├── tb_alu.v              # 24,640-vector exhaustive & load-priority testbench
│   ├── tb_prelay_script.source
│   └── tb_postlay_script.source
├── scripts/
│   ├── openlane/             # config.json, pin_order.cfg, and OpenLane/OpenROAD TCL scripts
│   └── klayout/              # def2gds.py, verilog2spice.py, integrate_padframe.py, cdl_gds_script.source
├── layout/                   # Signoff GDSII (OS0036_MicroNibble_ALU_04122026_v1.gds), DRC & MD5 checksum
└── reports/                  # STA timing reports, DRC reports, LVS verification summary & simulation log
```

---

## Quick Start (How to Use This Repo)

### 1. Run Exhaustive 24,640-Vector Simulation (Icarus Verilog)
```bash
# Prerequisites: sudo apt install iverilog
mkdir -p /tmp/alu_sim
iverilog -g2001 -Wall -o /tmp/alu_sim/alu.vvp rtl/alu.v tb/tb_alu.v
cd /tmp/alu_sim && vvp alu.vvp
```
Expected output:
```text
LOAD ORDER: TOTAL=24576 PASS=24576 FAIL=0
SIMULTANEOUS: TOTAL=64 PASS=64 FAIL=0
OVERALL TOTAL : 24640
OVERALL PASS  : 24640
OVERALL FAIL  : 0
FINAL STATUS  : ALL TESTS PASSED
```

### 2. Inspect Signoff GDSII & Verify Checksum
```bash
cd layout
md5sum -c OS0036_MicroNibble_ALU_04122026_v1_md5.txt
klayout OS0036_MicroNibble_ALU_04122026_v1.gds
```

---

## 16-Operation Opcode Table

| `opcode[3:0]` | Hex | Mnemonic | Operation | Uses `B` | Category |
|---|---|---|---|---|---|
| `0000` | `0x0` | `AND` | `A & B` | Yes | Logic |
| `0001` | `0x1` | `OR` | `A \| B` | Yes | Logic |
| `0010` | `0x2` | `XOR` | `A ^ B` | Yes | Logic |
| `0011` | `0x3` | `NOT A` | `~A` | No | Logic |
| `0100` | `0x4` | `NAND` | `~(A & B)` | Yes | Logic |
| `0101` | `0x5` | `NOR` | `~(A \| B)` | Yes | Logic |
| `0110` | `0x6` | `ADD` | `A + B (mod 16)` | Yes | Arithmetic |
| `0111` | `0x7` | `SUB` | `A - B (mod 16)` | Yes | Arithmetic |
| `1000` | `0x8` | `INC` | `A + 1 (mod 16)` | No | Arithmetic |
| `1001` | `0x9` | `DEC` | `A - 1 (mod 16)` | No | Arithmetic |
| `1010` | `0xA` | `ROL` | Rotate `A` left 1 bit | No | Rotate / Shift |
| `1011` | `0xB` | `ROR` | Rotate `A` right 1 bit | No | Rotate / Shift |
| `1100` | `0xC` | `SHL` | Logical shift `A` left 1 bit | No | Rotate / Shift |
| `1101` | `0xD` | `SHR` | Logical shift `A` right 1 bit | No | Rotate / Shift |
| `1110` | `0xE` | `XNOR` | `~(A ^ B)` | Yes | Logic |
| `1111` | `0xF` | `BIC` | `A & ~B` (bit clear) | Yes | Logic |

---

## Verification & Signoff Metrics Summary

| Stage / Metric | Verified Result | Artifact |
|---|---|---|
| **Technology / PDK** | SCL 0.8 µm CMOS (`open_source_scl_cp8d`) | [config.json](scripts/openlane/config.json) |
| **Die / Core Footprint** | `2.00 × 2.00 mm` chip (`1170 × 1170 µm` core) | [OS0036_MicroNibble_ALU_04122026_v1.gds](layout/OS0036_MicroNibble_ALU_04122026_v1.gds) |
| **Package** | 16-Pin DIP CoB (`11 × 22.80 mm`, `7.62 × 2.54 mm` pitch, `3 × 3 mm` DAP) | [Pinout Diagram](assets/05_package_pinout_16dip.png) |
| **Standard Cells** | `161` logic cells (`12` `DFFL11`), `489` fillers, `16` pads | [alu.gds](layout/alu.gds) |
| **STA (`10 MHz` / `100 ns`)** | Setup Slack **`+94.17 ns`**, Hold Slack **`+3.14 ns`**, WNS/TNS **`0.00 ns`** | [timing_report.txt](reports/sta/timing_report.txt) |
| **Exhaustive Sim (RTL & Post-Layout)** | **`24,640 / 24,640`** passed (`24,576` load-order + `64` priority, `0` fail) | [alu_rtl_sim_report.txt](reports/simulation/alu_rtl_sim_report.txt) |
| **KLayout DRC & LVS** | Core & Full-Chip DRC **`0` violations** · LVS **Clean Match** | [OS0036_MicroNibble_ALU_04122026_v1_drc.txt](layout/OS0036_MicroNibble_ALU_04122026_v1_drc.txt) · [LVS](reports/lvs/OS0036_lvs_summary.txt) |

---

## Documentation Package (`docs/`)

- **[Specification & User Guide (PDF)](docs/MicroNibble_ALU_MN-4_Specification_and_User_Guide.pdf)** — Complete ISA, register/load-priority truth tables, worked examples, and verification checklist.
- **[Full Technical Report (PDF)](docs/MicroNibble_ALU_Technical_Report.pdf)** & **[Word (DOCX)](docs/MicroNibble_ALU_Technical_Report.docx)** — Complete RTL-to-GDSII engineering report covering architecture, synthesis, P&R, STA, verification, and 16-pin DIP packaging.
- **[Hardware Datasheet (PDF)](docs/MicroNibble_ALU_Datasheet.pdf)** — Concise IC datasheet with electrical/timing parameters, pinout, and package dimensions.
- **[Project Presentation (PPTX)](docs/MicroNibble_ALU_Presentation.pptx)** — Slide deck with architecture, intermediate RTL/STA/waveform/layout results, and tape-out summary.

---

## Author & Links

**Suriya Prasanth M** — B.E. Electronics Engineering (VLSI Design & Technology), K.S. Rangasamy College of Technology *(Vice President, VLSI Engineers and Developers Association · Member, S2S Club)*  
*Designed, verified, and submitted for tape-out under the SCL 0.8 µm Open-Source MPW Programme.*

- **Portfolio:** [suriyaprasanthm21-portfolio.web.app](https://suriyaprasanthm21-portfolio.web.app)
- **LinkedIn:** [linkedin.com/in/suriya-prasanth-m-794108313](https://www.linkedin.com/in/suriya-prasanth-m-794108313/)
- **GitHub Profile:** [@Suriyaprasanthm](https://github.com/Suriyaprasanthm)
- **Sister Tape-Out ASICs:** [Rad-Hard 2-Bit Bus Arbiter (`arbiter_2b` — SCL `OS0330`)](https://github.com/Suriyaprasanthm/arbiter-2b-asic-scl08u) · [Multi-Mode Serial FIR Filter (`mm_fir` — SCL `OS0021`)](https://github.com/Suriyaprasanthm/mm-fir-asic-scl08u)
