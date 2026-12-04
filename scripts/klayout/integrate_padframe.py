#!/usr/bin/env python3
"""
Integrate original alu core GDS with customized frame2mmx2mm padframe in KLayout.
Generates:
  1. frame2mmx2mm_alu.gds & frame2mmx2mm_alu.cdl (customized padframe: 8x SPAD00, 4x OTPD01, 2x PVDD01, 2x PVSS01)
  2. OS0036_v1.gds & OS0036.cdl (padframe + core + cleanly routed I/O & power + OS0036 corner mark)
Run with:
  klayout -b -zz -r integrate_padframe.py
"""
import os
import pya

PROJ_DIR = "/labroot/OpenLane/designs/project_scl_cp8d/alu"
LVS_DRC_DIR = os.path.join(PROJ_DIR, "5_klayout/lvs_drc")
PADS_GDS = "/home/echiphub/my_dtech_cp8d/Open_Source_SCL_0.8micron_PDK_digital/open_source_scl_cp8d/open_pdks/scl_cp8d/libs.ref/digital_cp8d/gds/pads_cp8d.gds"
ORIG_V0_GDS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "os0036_corner_logo.gds")

FRAME_IN_GDS = os.path.join(LVS_DRC_DIR, "frame2mmx2mm.gds")
CORE_IN_GDS = os.path.join(LVS_DRC_DIR, "alu.gds")
CORE_EXTRACTED_CIR = os.path.join(LVS_DRC_DIR, "alu_extracted.cir")

FRAME_OUT_GDS = os.path.join(LVS_DRC_DIR, "frame2mmx2mm_alu.gds")
FRAME_OUT_CDL = os.path.join(LVS_DRC_DIR, "frame2mmx2mm_alu.cdl")

TOP_NAME = "OS0036"
TOP_OUT_GDS = os.path.join(LVS_DRC_DIR, "OS0036_MicroNibble_ALU_v1.gds")
TOP_OUT_CDL = os.path.join(LVS_DRC_DIR, "OS0036.cdl")

# Core clip box (just outside core PDN ring 324.3..1676.4 x 337.95..1664.7, well inside padframe 304.9..1695.1)
CLIP_XMIN = 315.0
CLIP_YMIN = 330.0
CLIP_XMAX = 1685.5
CLIP_YMAX = 1672.0


def um_box(layout, x1, y1, x2, y2):
    dbu = layout.dbu
    lx = int(round(min(x1, x2) / dbu))
    ly = int(round(min(y1, y2) / dbu))
    ux = int(round(max(x1, x2) / dbu))
    uy = int(round(max(y1, y2) / dbu))
    return pya.Box(lx, ly, ux, uy)


def add_rect(cell, layer_idx, layout, x1, y1, x2, y2):
    cell.shapes(layer_idx).insert(um_box(layout, x1, y1, x2, y2))


def add_via(cell, layout, m1, m2, via_l, cx, cy, pad_w=2.5, via_w=1.5):
    hp = pad_w / 2.0
    hv = via_w / 2.0
    add_rect(cell, m1, layout, cx - hp, cy - hp, cx + hp, cy + hp)
    add_rect(cell, m2, layout, cx - hp, cy - hp, cx + hp, cy + hp)
    add_rect(cell, via_l, layout, cx - hv, cy - hv, cx + hv, cy + hv)


def add_via_array(cell, layout, m1, m2, via_l, x1, y1, x2, y2, pitch=3.2, via_w=1.5):
    """Fill [x1, y1, x2, y2] with M1, M2 plates and an array of 1.5x1.5 vias."""
    add_rect(cell, m1, layout, x1, y1, x2, y2)
    add_rect(cell, m2, layout, x1, y1, x2, y2)
    hv = via_w / 2.0
    margin = 1.5
    cx = min(x1, x2) + margin
    while cx <= max(x1, x2) - margin + 1e-6:
        cy = min(y1, y2) + margin
        while cy <= max(y1, y2) - margin + 1e-6:
            add_rect(cell, via_l, layout, cx - hv, cy - hv, cx + hv, cy + hv)
            cy += pitch
        cx += pitch


def add_text(cell, layer_idx, layout, text_str, x, y):
    dbu = layout.dbu
    t = pya.Text(text_str, int(round(x / dbu)), int(round(y / dbu)))
    cell.shapes(layer_idx).insert(t)


def route_manhattan(cell, layout, m1, m2, via_l, pts, start_layer="M1", end_layer="M1", w=2.5):
    hw = w / 2.0
    seg_layers = []
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        if abs(y1 - y0) < 1e-6:
            seg_layers.append("M1")
        elif abs(x1 - x0) < 1e-6:
            seg_layers.append("M2")
        else:
            raise ValueError(f"Non-orthogonal segment: {pts[i]} -> {pts[i+1]}")

    for i, layer_name in enumerate(seg_layers):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        li = m1 if layer_name == "M1" else m2
        add_rect(
            cell, li, layout,
            min(x0, x1) - hw, min(y0, y1) - hw,
            max(x0, x1) + hw, max(y0, y1) + hw,
        )

    if seg_layers[0] != start_layer:
        add_via(cell, layout, m1, m2, via_l, pts[0][0], pts[0][1], pad_w=w)

    for i in range(len(seg_layers) - 1):
        if seg_layers[i] != seg_layers[i + 1]:
            add_via(cell, layout, m1, m2, via_l, pts[i + 1][0], pts[i + 1][1], pad_w=w)

    if seg_layers[-1] != end_layer:
        add_via(cell, layout, m1, m2, via_l, pts[-1][0], pts[-1][1], pad_w=w)


def build_custom_padframe():
    layout = pya.Layout()
    layout.read(FRAME_IN_GDS)

    pads_layout = pya.Layout()
    pads_layout.read(PADS_GDS)

    otpd01_cell = layout.create_cell("OTPD01")
    otpd01_cell.copy_tree(pads_layout.cell("OTPD01"))

    spad00_cell = layout.cell("SPAD00")
    if spad00_cell is None:
        spad00_cell = layout.create_cell("SPAD00")
        spad00_cell.copy_tree(pads_layout.cell("SPAD00"))

    top = layout.cell("frame2mmx2mm")
    m2 = layout.layer(10, 0)
    m2l = layout.layer(10, 7)

    # Remove old PAD2_OUT and PAD4_OUT labels since PAD2 and PAD4 become OTPD01 outputs
    to_remove = []
    for s in top.shapes(m2l).each():
        if s.is_text() and s.text.string in ("PAD2_OUT", "PAD4_OUT"):
            to_remove.append(s)
    for s in to_remove:
        top.shapes(m2l).erase(s)

    # Pad replacements matching 16-pin DIP pinout:
    #   PAD1..PAD4 (result[3..0]) -> OTPD01
    #   PAD5 (clk), PAD7 (data_in[0]), PAD9 (data_in[2]), PAD11 (load_op) -> SPAD00 (replacing ASPAD00)
    #   PAD6 (load_a), PAD8 (data_in[1]), PAD10 (data_in[3]), PAD12 (load_b) -> already SPAD00
    insts = list(top.each_inst())

    otpd_map = {
        3: ("PAD1_IN", 522.25, 303.5),
        4: ("PAD2_IN", 872.25, 303.5),
        5: ("PAD3_IN", 1222.25, 303.5),
        6: ("PAD4_IN", 1572.25, 303.5),
    }
    for idx, (lbl, lx, ly) in otpd_map.items():
        inst = insts[idx]
        inst.cell = otpd01_cell
        add_rect(top, m2, layout, lx - 1.25, ly - 1.25, lx + 1.25, ly + 1.25)
        add_text(top, m2l, layout, lbl, lx, ly)

    spad_map = {
        14: ("PAD5_OUT",  1696.5, 520.6),
        10: ("PAD7_OUT",  1570.6, 1696.5),
        8:  ("PAD9_OUT",  870.6,  1696.5),
        0:  ("PAD11_OUT", 303.5,  1436.15),
    }
    for idx, (lbl, lx, ly) in spad_map.items():
        inst = insts[idx]
        assert inst.cell.name == "ASPAD00", f"Expected ASPAD00 at inst[{idx}], got {inst.cell.name}"
        inst.cell = spad00_cell
        add_rect(top, m2, layout, lx - 1.25, ly - 1.25, lx + 1.25, ly + 1.25)
        add_text(top, m2l, layout, lbl, lx, ly)

    # Also ensure existing SPAD00 PAD6/8/10/12 have clean M2 stubs right at the inner edge
    existing_spad_stubs = [
        (1696.5, 1436.15),  # PAD6
        (1220.6, 1696.5),   # PAD8
        (520.6,  1696.5),   # PAD10
        (303.5,  520.6),    # PAD12
    ]
    for lx, ly in existing_spad_stubs:
        add_rect(top, m2, layout, lx - 1.25, ly - 1.25, lx + 1.25, ly + 1.25)

    layout.write(FRAME_OUT_GDS)
    print(f"Wrote customized padframe GDS: {FRAME_OUT_GDS}")

    frame_cdl = """* Customized frame2mmx2mm padframe for MicroNibble ALU OS0036
* PAD1..PAD4 = OTPD01 (outputs), PAD5..PAD12 = SPAD00 (inputs)

.SUBCKT frame2mmx2mm PAD1 PAD2 PAD3 PAD4 PAD5 PAD6 PAD7 PAD8 PAD9 PAD10 PAD11 PAD12 PAD1_IN PAD2_IN PAD3_IN PAD4_IN PAD5_OUT PAD6_OUT PAD7_OUT PAD8_OUT PAD9_OUT PAD10_OUT PAD11_OUT PAD12_OUT VDD GROUND

x1  GROUND PAD1  VDD PAD1_IN   OTPD01
x2  GROUND PAD2  VDD PAD2_IN   OTPD01
x3  GROUND PAD3  VDD PAD3_IN   OTPD01
x4  GROUND PAD4  VDD PAD4_IN   OTPD01
x5  GROUND PAD5  PAD5_OUT  VDD SPAD00
x6  GROUND PAD6  PAD6_OUT  VDD SPAD00
x7  GROUND PAD7  PAD7_OUT  VDD SPAD00
x8  GROUND PAD8  PAD8_OUT  VDD SPAD00
x9  GROUND PAD9  PAD9_OUT  VDD SPAD00
x10 GROUND PAD10 PAD10_OUT VDD SPAD00
x11 GROUND PAD11 PAD11_OUT VDD SPAD00
x12 GROUND PAD12 PAD12_OUT VDD SPAD00

x13 VDD GROUND PVDD01
x14 GROUND VDD PVSS01
x15 VDD GROUND PVDD01
x16 GROUND VDD PVSS01

.ends frame2mmx2mm

.include io_pad_cp8d.cdl
"""
    with open(FRAME_OUT_CDL, "w") as f:
        f.write(frame_cdl)
    print(f"Wrote customized padframe CDL: {FRAME_OUT_CDL}")


def prepare_trimmed_core(top_layout):
    """Read original alu.gds and trim ONLY the outer pin stubs outside [CLIP_XMIN..CLIP_XMAX, CLIP_YMIN..CLIP_YMAX]."""
    cl = pya.Layout()
    cl.read(CORE_IN_GDS)
    src_core = cl.cell("alu")

    core_cell = top_layout.create_cell("alu")
    core_cell.copy_tree(src_core)

    dbu = top_layout.dbu
    clip_box = um_box(top_layout, CLIP_XMIN, CLIP_YMIN, CLIP_XMAX, CLIP_YMAX)

    # Remove VIA_M2_M1 instances outside clip_box
    vias_to_del = []
    for inst in core_cell.each_inst():
        if inst.cell.name == "VIA_M2_M1" and not clip_box.contains(inst.bbox().center()):
            vias_to_del.append(inst)
    for inst in vias_to_del:
        inst.delete()

    # Clip M1 (8/0) and M2 (10/0) shapes outside clip_box
    for lnum in (8, 10):
        li = top_layout.layer(lnum, 0)
        new_shapes = []
        del_shapes = []
        for s in core_cell.shapes(li).each():
            if s.is_text():
                continue
            b = s.bbox()
            if not b.inside(clip_box):
                del_shapes.append(s)
                inter = b & clip_box
                if not inter.empty() and inter.width() > 0 and inter.height() > 0:
                    new_shapes.append(inter)
        for s in del_shapes:
            core_cell.shapes(li).erase(s)
        for nb in new_shapes:
            core_cell.shapes(li).insert(nb)

    # Replace signal pin labels at clipped pin endpoints (for clean core pin visibility)
    m1l = top_layout.layer(8, 7)
    m2l = top_layout.layer(10, 7)
    for li in (m1l, m2l):
        old_lbls = [s for s in core_cell.shapes(li).each() if s.is_text() and s.text.string not in ("VDD", "GROUND")]
        for s in old_lbls:
            core_cell.shapes(li).erase(s)

    clipped_pins = [
        (m1l, "load_b",     315.0,  843.60),
        (m1l, "load_op",    315.0,  973.10),
        (m1l, "clk",        1685.5, 1080.40),
        (m1l, "load_a",     1685.5, 1132.20),
        (m2l, "data_in[3]", 770.25, 1671.50),
        (m2l, "data_in[2]", 547.95, 1671.50),
        (m2l, "data_in[1]", 1148.55, 1671.50),
        (m2l, "data_in[0]", 1292.85, 1671.50),
        (m2l, "result[3]",  813.15, 330.50),
        (m2l, "result[2]",  949.65, 330.50),
        (m2l, "result[1]",  1039.35, 330.50),
        (m2l, "result[0]",  1175.85, 330.50),
    ]
    for li, pname, px, py in clipped_pins:
        add_text(core_cell, li, top_layout, pname, px, py)

    return core_cell


def copy_corner_branding(top_layout, top_cell):
    """Preserve the OS0036 corner label & swatches from os0036_corner_logo.gds (bottom-left corner)."""
    if not os.path.exists(ORIG_V0_GDS):
        return
    vl = pya.Layout()
    vl.read(ORIG_V0_GDS)
    vtop = vl.cell("OS0036")
    if vtop is None:
        return

    # Copy char_I0, char_I3, char_I6 cells and instances
    char_map = {}
    for cname in ("char_I0", "char_I3", "char_I6"):
        sc = vl.cell(cname)
        if sc is not None:
            dc = top_layout.create_cell(cname)
            dc.copy_tree(sc)
            char_map[cname] = dc

    for inst in vtop.each_inst():
        if inst.cell.name in char_map:
            top_cell.insert(pya.DCellInstArray(char_map[inst.cell.name].cell_index(), inst.dtrans))

    # Copy corner logo/swatch shapes in bbox (60, 130; 345, 200)
    corner_box = um_box(vl, 60.0, 130.0, 345.0, 200.0)
    for linfo in vl.layer_infos():
        src_li = vl.layer(linfo)
        dst_li = top_layout.layer(linfo.layer, linfo.datatype)
        for s in vtop.shapes(src_li).each():
            if not s.is_text() and s.bbox().inside(corner_box):
                top_cell.shapes(dst_li).insert(s)


def build_top_chip():
    top_layout = pya.Layout()
    top_layout.dbu = 0.001
    top_cell = top_layout.create_cell(TOP_NAME)

    fl = pya.Layout()
    fl.read(FRAME_OUT_GDS)
    frame_cell = top_layout.create_cell("frame2mmx2mm")
    frame_cell.copy_tree(fl.cell("frame2mmx2mm"))

    core_cell = prepare_trimmed_core(top_layout)

    # Place frame at (0, 0) and core at (0, 0) (core CORE_AREA 415..1585 is already centered in 0..2000)
    top_cell.insert(pya.DCellInstArray(frame_cell.cell_index(), pya.DTrans(pya.DTrans.R0, 0.0, 0.0)))
    top_cell.insert(pya.DCellInstArray(core_cell.cell_index(), pya.DTrans(pya.DTrans.R0, 0.0, 0.0)))

    # Preserve OS0036 corner artwork
    copy_corner_branding(top_layout, top_cell)

    m1 = top_layout.layer(8, 0)
    m2 = top_layout.layer(10, 0)
    via_l = top_layout.layer(9, 0)
    m1l = top_layout.layer(8, 7)
    m2l = top_layout.layer(10, 7)

    # ------------------------------------------------------------------
    # 1. Signal I/O Routing (12 pads <-> 12 core pins)
    # ------------------------------------------------------------------
    # Bottom outputs: result[3..0] -> PAD1..PAD4 (OTPD01 IN1 on M2 at y=304.9)
    # result[3] (M2 @ 813.15, 330.0) -> PAD1 (M2 @ 522.25, 303.0)
    route_manhattan(top_cell, top_layout, m1, m2, via_l,
                    [(813.15, 331.0), (813.15, 328.0), (522.25, 328.0), (522.25, 303.0)],
                    start_layer="M2", end_layer="M2", w=2.5)
    # result[2] (M2 @ 949.65, 330.0) -> PAD2 (M2 @ 872.25, 303.0)
    route_manhattan(top_cell, top_layout, m1, m2, via_l,
                    [(949.65, 331.0), (949.65, 321.0), (872.25, 321.0), (872.25, 303.0)],
                    start_layer="M2", end_layer="M2", w=2.5)
    # result[1] (M2 @ 1039.35, 330.0) -> PAD3 (M2 @ 1222.25, 303.0)
    route_manhattan(top_cell, top_layout, m1, m2, via_l,
                    [(1039.35, 331.0), (1039.35, 321.0), (1222.25, 321.0), (1222.25, 303.0)],
                    start_layer="M2", end_layer="M2", w=2.5)
    # result[0] (M2 @ 1175.85, 330.0) -> PAD4 (M2 @ 1572.25, 303.0)
    route_manhattan(top_cell, top_layout, m1, m2, via_l,
                    [(1175.85, 331.0), (1175.85, 328.0), (1572.25, 328.0), (1572.25, 303.0)],
                    start_layer="M2", end_layer="M2", w=2.5)

    # Top inputs: data_in[3..0] <- PAD10..PAD7 (SPAD00 OUT1 on M2 at y=1695.1)
    # data_in[3] (M2 @ 770.25, 1672.0) <- PAD10 (M2 @ 520.60, 1697.0)
    route_manhattan(top_cell, top_layout, m1, m2, via_l,
                    [(770.25, 1671.0), (770.25, 1673.0), (520.60, 1673.0), (520.60, 1697.0)],
                    start_layer="M2", end_layer="M2", w=2.5)
    # data_in[2] (M2 @ 547.95, 1672.0) <- PAD9 (M2 @ 870.60, 1697.0)
    route_manhattan(top_cell, top_layout, m1, m2, via_l,
                    [(547.95, 1671.0), (547.95, 1682.0), (870.60, 1682.0), (870.60, 1697.0)],
                    start_layer="M2", end_layer="M2", w=2.5)
    # data_in[1] (M2 @ 1148.55, 1672.0) <- PAD8 (M2 @ 1220.60, 1697.0)
    route_manhattan(top_cell, top_layout, m1, m2, via_l,
                    [(1148.55, 1671.0), (1148.55, 1673.0), (1220.60, 1673.0), (1220.60, 1697.0)],
                    start_layer="M2", end_layer="M2", w=2.5)
    # data_in[0] (M2 @ 1292.85, 1672.0) <- PAD7 (M2 @ 1570.60, 1697.0)
    route_manhattan(top_cell, top_layout, m1, m2, via_l,
                    [(1292.85, 1671.0), (1292.85, 1682.0), (1570.60, 1682.0), (1570.60, 1697.0)],
                    start_layer="M2", end_layer="M2", w=2.5)

    # Left inputs: load_b (M1 @ 315.0, 843.60) <- PAD12 (M2 @ 304.9, 520.60)
    #              load_op (M1 @ 315.0, 973.10) <- PAD11 (M2 @ 304.9, 1436.15)
    # Note: pad entry across x=304.9 must stay on M2 (over frame M1 VDD ring)
    # load_b: M1 at (315.0, 843.60) -> via to M2 -> vertical M2 down to (315.0, 520.60) -> M2 left to (300.0, 520.60)
    route_manhattan(top_cell, top_layout, m1, m2, via_l,
                    [(316.0, 843.60), (315.0, 843.60), (315.0, 520.60)],
                    start_layer="M1", end_layer="M2", w=2.5)
    add_rect(top_cell, m2, top_layout, 300.0, 520.60 - 1.25, 316.25, 520.60 + 1.25)

    # load_op: M1 at (319.0, 973.10) -> vertical M1 up to (319.0, 1436.15) (under Left GROUND M2) -> via to M2 -> M2 left to (300.0, 1436.15)
    add_rect(top_cell, m1, top_layout, 314.0, 971.85, 320.25, 974.35)
    add_rect(top_cell, m1, top_layout, 317.75, 973.10, 320.25, 1437.40)
    add_via(top_cell, top_layout, m1, m2, via_l, 319.0, 1436.15, pad_w=2.5)
    add_rect(top_cell, m2, top_layout, 300.0, 1436.15 - 1.25, 320.25, 1436.15 + 1.25)

    # Right inputs: clk (M1 @ 1685.5, 1080.40) <- PAD5 (M2 @ 1695.1, 520.60)
    #               load_a (M1 @ 1685.5, 1132.20) <- PAD6 (M2 @ 1695.1, 1436.15)
    # clk: M1 at (1681.0, 1080.40) -> vertical M1 down to (1681.0, 520.60) (under Right GROUND M2) -> via to M2 -> M2 right to (1700.0, 520.60)
    add_rect(top_cell, m1, top_layout, 1679.75, 1079.15, 1686.5, 1081.65)
    add_rect(top_cell, m1, top_layout, 1679.75, 519.35, 1682.25, 1080.40)
    add_via(top_cell, top_layout, m1, m2, via_l, 1681.0, 520.60, pad_w=2.5)
    add_rect(top_cell, m2, top_layout, 1679.75, 520.60 - 1.25, 1700.0, 520.60 + 1.25)

    # load_a: M1 at (1685.5, 1132.20) -> via to M2 -> vertical M2 up to (1685.5, 1436.15) -> M2 right to (1700.0, 1436.15)
    route_manhattan(top_cell, top_layout, m1, m2, via_l,
                    [(1684.5, 1132.20), (1685.5, 1132.20), (1685.5, 1436.15)],
                    start_layer="M1", end_layer="M2", w=2.5)
    add_rect(top_cell, m2, top_layout, 1684.25, 1436.15 - 1.25, 1700.0, 1436.15 + 1.25)

    # ------------------------------------------------------------------
    # 2. Power Routing: VDD (M1 straps) and GROUND (M2 straps + via arrays)
    # ------------------------------------------------------------------
    # VDD: connect padframe M1 VDD ring (y=214.2..304.9 and y=1695.1..1785.8)
    # directly to core outer M1 VDD ring (y=337.95..367.95 and y=1634.7..1664.7)
    # at x=380..450 and x=1600..1650 (100% clear of all signals)
    add_rect(top_cell, m1, top_layout, 380.0, 290.0, 450.0, 355.0)     # Bottom-Left VDD
    add_rect(top_cell, m1, top_layout, 1605.0, 290.0, 1650.0, 355.0)   # Bottom-Right VDD
    add_rect(top_cell, m1, top_layout, 380.0, 1645.0, 450.0, 1710.0)   # Top-Left VDD
    add_rect(top_cell, m1, top_layout, 1605.0, 1645.0, 1650.0, 1710.0) # Top-Right VDD

    # GROUND (Left PVSS01: M2 at x=214.2..304.9, y=1109.65..1170.95):
    # Tap core top M1 GROUND ring (y=1601.7..1631.7) at x=390..430 with via array,
    # cross over core top M1 VDD ring (y=1634.7..1664.7) on M2, route left in top channel (y=1670..1690),
    # go south at x=307..322, hop under load_op (y=1436.15) via M1 at x=307..315, and join Left PVSS01 M2.
    add_via_array(top_cell, top_layout, m1, m2, via_l, 392.0, 1604.0, 428.0, 1629.0)
    add_rect(top_cell, m2, top_layout, 392.0, 1604.0, 412.0, 1690.0)
    add_rect(top_cell, m2, top_layout, 307.0, 1670.0, 412.0, 1690.0)
    add_rect(top_cell, m2, top_layout, 307.0, 1446.0, 322.0, 1690.0)
    add_via_array(top_cell, top_layout, m1, m2, via_l, 307.0, 1446.0, 315.5, 1458.0)
    add_rect(top_cell, m1, top_layout, 307.0, 1414.0, 315.5, 1458.0)  # passes cleanly under load_op M2 & left of load_op M1 (x=317.75)
    add_via_array(top_cell, top_layout, m1, m2, via_l, 307.0, 1414.0, 315.5, 1426.0)
    add_rect(top_cell, m2, top_layout, 307.0, 1109.65, 322.0, 1426.0)
    add_rect(top_cell, m2, top_layout, 295.0, 1109.65, 322.0, 1170.95)

    # GROUND (Right PVSS01: M2 at x=1695.1..1785.8, y=759.65..820.95):
    # Tap core bottom M1 GROUND ring (y=370.95..400.95) at x=1580..1612 with via array,
    # cross over core bottom M1 VDD ring (y=337.95..367.95) on M2, route right in bottom channel (y=310..330),
    # go north at x=1678.5..1693.0, hop under clk (y=520.60) via M1 at x=1684.5..1693.0, and join Right PVSS01 M2.
    add_via_array(top_cell, top_layout, m1, m2, via_l, 1580.0, 373.0, 1612.0, 398.0)
    add_rect(top_cell, m2, top_layout, 1588.0, 310.0, 1612.0, 398.0)
    add_rect(top_cell, m2, top_layout, 1588.0, 310.0, 1693.0, 330.0)
    add_rect(top_cell, m2, top_layout, 1678.5, 310.0, 1693.0, 510.0)
    add_via_array(top_cell, top_layout, m1, m2, via_l, 1684.5, 498.0, 1693.0, 510.0)
    add_rect(top_cell, m1, top_layout, 1684.5, 498.0, 1693.0, 543.0)  # passes cleanly under clk M2 & right of clk M1 (x=1682.25)
    add_via_array(top_cell, top_layout, m1, m2, via_l, 1684.5, 531.0, 1693.0, 543.0)
    add_rect(top_cell, m2, top_layout, 1678.5, 531.0, 1693.0, 820.95)
    add_rect(top_cell, m2, top_layout, 1678.5, 759.65, 1705.0, 820.95)

    # ------------------------------------------------------------------
    # 3. Top-level external pin labels on OS0036 for LVS port extraction
    # ------------------------------------------------------------------
    top_pin_labels = [
        (m2l, "PAD1",   403.450,  110.824),
        (m2l, "PAD2",   752.110,  108.334),
        (m2l, "PAD3",   1101.766, 119.541),
        (m2l, "PAD4",   1449.430, 125.518),
        (m2l, "PAD5",   1860.849, 411.342),
        (m2l, "PAD6",   1856.473, 1526.790),
        (m2l, "PAD7",   1462.513, 1876.589),
        (m2l, "PAD8",   1127.719, 1869.325),
        (m2l, "PAD9",   751.425,  1866.237),
        (m2l, "PAD10",  403.665,  1869.252),
        (m2l, "PAD11",  97.282,   1521.926),
        (m2l, "PAD12",  89.986,   408.586),
        (m1l, "GROUND", 17.122,   1323.041),
        (m1l, "VDD",    235.034,  1323.041),
    ]
    for li, name, x, y in top_pin_labels:
        add_text(top_cell, li, top_layout, name, x, y)

    top_layout.write(TOP_OUT_GDS)
    print(f"Wrote top chip GDS: {TOP_OUT_GDS}")

    # ------------------------------------------------------------------
    # 4. Build top-level CDL matching OS0036 using alu + stdcells from alu_extracted.cir
    # ------------------------------------------------------------------
    with open(CORE_EXTRACTED_CIR, "r") as f:
        cir_lines = f.readlines()

    # Keep all .SUBCKT definitions from alu_extracted.cir (alu + stdcell primitives)
    core_and_stdcells = []
    for line in cir_lines:
        s = line.strip()
        if s.startswith("*") or not s:
            if not core_and_stdcells:
                continue
        core_and_stdcells.append(line)

    # Extract header pin order of .SUBCKT alu
    hdr_tokens = []
    in_alu = False
    for line in cir_lines:
        s = line.strip()
        if s.upper().startswith(".SUBCKT ALU "):
            in_alu = True
            hdr_tokens.extend(s.split()[2:])
        elif in_alu and s.startswith("+"):
            hdr_tokens.extend(s[1:].strip().split())
        elif in_alu:
            break

    # Map pin names to top-level signal nets
    net_map = {
        "result[3]": "RESULT[3]",
        "result[2]": "RESULT[2]",
        "result[1]": "RESULT[1]",
        "result[0]": "RESULT[0]",
        "data_in[3]": "DATA_IN[3]",
        "data_in[2]": "DATA_IN[2]",
        "data_in[1]": "DATA_IN[1]",
        "data_in[0]": "DATA_IN[0]",
        "clk": "CLK",
        "load_a": "LOAD_A",
        "load_b": "LOAD_B",
        "load_op": "LOAD_OP",
        "VDD": "VDD",
        "GROUND": "GROUND",
    }
    xcore_nets = " ".join(net_map[p] for p in hdr_tokens)

    top_cdl = f"""* Top-level Padframe-Integrated CDL for {TOP_NAME} (MicroNibble ALU MN-4 v1)
.INCLUDE io_pad_cp8d.cdl

* ---- Customized Padframe Subcircuit ----
.SUBCKT frame2mmx2mm PAD1 PAD2 PAD3 PAD4 PAD5 PAD6 PAD7 PAD8 PAD9 PAD10 PAD11 PAD12 PAD1_IN PAD2_IN PAD3_IN PAD4_IN PAD5_OUT PAD6_OUT PAD7_OUT PAD8_OUT PAD9_OUT PAD10_OUT PAD11_OUT PAD12_OUT VDD GROUND
x1  GROUND PAD1  VDD PAD1_IN   OTPD01
x2  GROUND PAD2  VDD PAD2_IN   OTPD01
x3  GROUND PAD3  VDD PAD3_IN   OTPD01
x4  GROUND PAD4  VDD PAD4_IN   OTPD01
x5  GROUND PAD5  PAD5_OUT  VDD SPAD00
x6  GROUND PAD6  PAD6_OUT  VDD SPAD00
x7  GROUND PAD7  PAD7_OUT  VDD SPAD00
x8  GROUND PAD8  PAD8_OUT  VDD SPAD00
x9  GROUND PAD9  PAD9_OUT  VDD SPAD00
x10 GROUND PAD10 PAD10_OUT VDD SPAD00
x11 GROUND PAD11 PAD11_OUT VDD SPAD00
x12 GROUND PAD12 PAD12_OUT VDD SPAD00
x13 VDD GROUND PVDD01
x14 GROUND VDD PVSS01
x15 VDD GROUND PVDD01
x16 GROUND VDD PVSS01
.ENDS frame2mmx2mm

* ---- Core Digital Design & Standard Cell Subcircuits (from alu.gds) ----
{"".join(core_and_stdcells)}

* ---- Top-Level Chip Subcircuit ----
.SUBCKT {TOP_NAME} PAD1 PAD2 PAD3 PAD4 PAD5 PAD6 PAD7 PAD8 PAD9 PAD10 PAD11 PAD12 VDD GROUND
XFRAME PAD1 PAD2 PAD3 PAD4 PAD5 PAD6 PAD7 PAD8 PAD9 PAD10 PAD11 PAD12 RESULT[3] RESULT[2] RESULT[1] RESULT[0] CLK LOAD_A DATA_IN[0] DATA_IN[1] DATA_IN[2] DATA_IN[3] LOAD_OP LOAD_B VDD GROUND frame2mmx2mm
XCORE {xcore_nets} alu
.ENDS {TOP_NAME}
"""
    with open(TOP_OUT_CDL, "w") as f:
        f.write(top_cdl)
    print(f"Wrote top chip CDL: {TOP_OUT_CDL}")


if __name__ == "__main__":
    build_custom_padframe()
    build_top_chip()
