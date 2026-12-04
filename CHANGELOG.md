# Changelog

## [v1.1.0-tapeout] - 2026-12-04
- Fixed padframe integration and core-to-pad routing in `OS0036_MicroNibble_ALU_04122026_v1.gds`.
- Replaced `ASPAD00`/`SPAD00` pads on `PAD1`–`PAD4` (`result[3:0]`) with `OTPD01` output drivers, and replaced `ASPAD00` pads on `PAD5` (`clk`), `PAD7` (`data_in[0]`), `PAD9` (`data_in[2]`), and `PAD11` (`load_op`) with `SPAD00` input pads.
- Re-routed all 12 I/O signals (entering pads cleanly on M2 over the padframe M1 `VDD` ring) and connected `VDD` and both `PVSS01` `GROUND` rails cleanly via `scripts/klayout/integrate_padframe.py`.
- Verified **0 DRC violations** (`drc.lydrc` & `cp8d_drc.drc`) and **LVS Clean** (`Congratulations! Netlists match.`) on both customized padframe and full chip `OS0036`.

## [v1.0.0-tapeout] - 2026-11-29
- Initial public release of MicroNibble ALU (`MN-4`, Silicon No. `OS0036`, SCL 0.8 µm CP8D).
- Includes `alu.v` RTL, 24,640-vector exhaustive RTL/post-layout testbench, OpenLane/KLayout flow scripts, and `OS0036_MicroNibble_ALU_19102026_v0.gds` (0 DRC, STA closed at 10 MHz).
- Includes updated 16-pin DIP CoB pinout (`11 × 22.80 mm`), Specification & User Guide, Technical Report (PDF/DOCX), Datasheet (PDF), and Presentation (PPTX).
