#!/usr/bin/env python3
"""
Test generator for NAS Fan Carrier PCB to achieve 0 DRC violations.
"""
import os
import sys
import pcbnew

def mm(val): return pcbnew.FromMM(val)
def vec(x_mm, y_mm): return pcbnew.VECTOR2I(mm(x_mm), mm(y_mm))

FP_LIB_BASE = '/usr/share/kicad/footprints/'

LIB_MAP = {
    'SOCKET_1X15': ('Connector_PinSocket_2.54mm.pretty', 'PinSocket_1x15_P2.54mm_Vertical'),
    'SOCKET_2X05': ('Connector_PinSocket_2.54mm.pretty', 'PinSocket_2x05_P2.54mm_Vertical'),
    'HEADER_1X03': ('Connector_PinHeader_2.54mm.pretty', 'PinHeader_1x03_P2.54mm_Vertical'),
    'TERM_2P_508': ('TerminalBlock_Phoenix.pretty', 'TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal'),
    'TO220_VERT':  ('Package_TO_SOT_THT.pretty', 'TO-220-3_Vertical'),
    'DO41_HORIZ':  ('Diode_THT.pretty', 'D_DO-41_SOD81_P7.62mm_Horizontal'),
    'R_AXIAL':     ('Resistor_THT.pretty', 'R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal'),
}

PLACEMENTS = {
    # Bottom Edge: Motherboard USB 2.0 Header (2x5 socket)
    "J_USB":  ("SOCKET_2X05", 35.00, 47.50, 270),

    # Top Edge:
    # J_PWR: 12V/GND (Pad 1=+12V at X=9.00, Pad 2=GND at X=3.92, Y=5.50)
    "J_PWR":  ("TERM_2P_508",  9.00,  5.50, 180),
    # J_FAN1: (Pad 1=DRAIN at X=14.00, Pad 2=+12V at X=14.00, Pad 3=TACH_RAW at X=14.00, Y=5.50..10.58)
    "J_FAN1": ("HEADER_1X03", 14.00,  5.50, 0),
    # J_FAN2: (Pad 1=DRAIN at X=18.00, Pad 2=+12V at X=18.00, Pad 3=NC at X=18.00, Y=5.50..10.58)
    "J_FAN2": ("HEADER_1X03", 18.00,  5.50, 0),
    # J_NTC: (Pad 1=+5V at X=41.50, Pad 2=NTC_DIV at X=46.58, Y=5.50)
    "J_NTC":  ("TERM_2P_508", 41.50,  5.50, 0),

    # Center: Arduino Nano sockets
    "U1_L":   ("SOCKET_1X15", 22.50,  3.80, 0),
    "U1_R":   ("SOCKET_1X15", 37.74,  3.80, 0),

    # Left Domain:
    # D1: 1N4007 Flyback (Pad 1=+12V at X=9.00, Y=10.00; Pad 2=DRAIN at X=9.00, Y=17.62)
    "D1":     ("DO41_HORIZ",   9.00, 10.00, 90),
    # D2: 1N4007 Tachometer at X=12.00 (Pad 1=TACH_RAW at X=12.00, Y=13.00; Pad 2=TACH_INT at X=19.62, Y=13.00)
    "D2":     ("DO41_HORIZ",  12.00, 13.00, 0),
    # Q1: IRLZ44N (Pad 1=GATE at X=9.00, Pad 2=DRAIN at X=6.46, Pad 3=GND at X=3.92, Y=22.00)
    "Q1":     ("TO220_VERT",   9.00, 22.00, 180),
    # R2: 220R Gate Resistor (Pad 1=GATE at X=9.00, Pad 2=PWM_OUT at X=16.62, Y=28.00)
    "R2":     ("R_AXIAL",      9.00, 28.00, 0),
    # R3: 100k Pull-down Resistor (Pad 1=GATE at X=9.00, Pad 2=GND at X=16.62, Y=34.00)
    "R3":     ("R_AXIAL",      9.00, 34.00, 0),

    # Right Domain:
    # R1: 10k NTC Divider Resistor (rot=270: Pad 1=NTC_DIV at X=45.00, Y=20.00; Pad 2=GND at X=45.00, Y=27.62)
    "R1":     ("R_AXIAL",     45.00, 20.00, 270),
}

PAD_NETS = {
    "J_PWR":  {"1": "+12V", "2": "GND"},
    "J_FAN1": {"1": "DRAIN", "2": "+12V", "3": "TACH_RAW"},
    "J_FAN2": {"1": "DRAIN", "2": "+12V"},
    "D1":     {"1": "+12V", "2": "DRAIN"},
    "D2":     {"1": "TACH_RAW", "2": "TACH_INT"},
    "Q1":     {"1": "GATE", "2": "DRAIN", "3": "GND"},
    "R2":     {"1": "GATE", "2": "PWM_OUT"},
    "R3":     {"1": "GATE", "2": "GND"},

    "J_USB":  {"1": "+5V", "2": "+5V", "7": "GND", "8": "GND"},
    "J_NTC":  {"1": "+5V", "2": "NTC_DIV"},
    "R1":     {"1": "NTC_DIV", "2": "GND"},

    "U1_L":   {"4": "GND", "5": "TACH_INT", "12": "PWM_OUT"},
    "U1_R":   {"2": "GND", "4": "+5V", "12": "NTC_DIV"}
}

def build_board(output_path):
    board = pcbnew.BOARD()

    ds = board.GetDesignSettings()
    ds.m_MinClearance = mm(0.5)
    ds.m_TrackMinWidth = mm(0.8)
    ds.m_SolderMaskMinWidth = mm(0.0)

    # Edge Cuts: 50.0 x 50.0 mm
    edge_cuts = pcbnew.Edge_Cuts
    lines = [
        ((0, 0), (50, 0)),
        ((50, 0), (50, 50)),
        ((50, 50), (0, 50)),
        ((0, 50), (0, 0))
    ]
    for start, end in lines:
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetLayer(edge_cuts)
        seg.SetStart(vec(start[0], start[1]))
        seg.SetEnd(vec(end[0], end[1]))
        seg.SetWidth(mm(0.2))
        board.Add(seg)

    # Nets
    net_names = ["GND", "+12V", "+5V", "DRAIN", "GATE", "PWM_OUT", "NTC_DIV", "TACH_RAW", "TACH_INT"]
    nets = {}
    for name in net_names:
        net = pcbnew.NETINFO_ITEM(board, name)
        board.Add(net)
        nets[name] = net

    # Footprints
    loaded_fps = {}
    for ref, (alias, x, y, rot) in PLACEMENTS.items():
        lib_pretty, fp_name = LIB_MAP[alias]
        fp_path = os.path.join(FP_LIB_BASE, lib_pretty)
        fp = pcbnew.FootprintLoad(fp_path, fp_name)
        if not fp:
            raise RuntimeError(f"Could not load: {lib_pretty}/{fp_name}")
        fp.SetReference(ref)
        fp.SetPosition(vec(x, y))
        fp.SetOrientation(pcbnew.EDA_ANGLE(rot, pcbnew.DEGREES_T))

        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)

        is_dense = alias in ['SOCKET_1X15', 'SOCKET_2X05', 'HEADER_1X03', 'TO220_VERT']
        pad_dia = mm(1.95) if is_dense else mm(2.30)

        for pad in fp.Pads():
            pad.SetSize(pcbnew.VECTOR2I(pad_dia, pad_dia))
            pad.SetDrillSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))

            lset = pad.GetLayerSet()
            lset.RemoveLayer(pcbnew.F_Mask)
            lset.RemoveLayer(pcbnew.B_Mask)
            pad.SetLayerSet(lset)

        board.Add(fp)
        loaded_fps[ref] = fp

    # Connect Nets
    for ref, pad_map in PAD_NETS.items():
        fp = loaded_fps[ref]
        for pad_num, net_name in pad_map.items():
            pad = fp.FindPadByNumber(pad_num)
            if pad and net_name in nets:
                pad.SetNet(nets[net_name])

    # Silk text
    txt = pcbnew.PCB_TEXT(board)
    txt.SetLayer(pcbnew.F_SilkS)
    txt.SetText("NAS FAN CARRIER v2.0 - DAUGHTERBOARD")
    txt.SetPosition(vec(25.0, 1.5))
    txt.SetTextSize(pcbnew.VECTOR2I(mm(1.2), mm(1.2)))
    txt.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    board.Add(txt)

    def add_track(net_name, points, width_mm):
        net = nets[net_name]
        for i in range(len(points) - 1):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(vec(points[i][0], points[i][1]))
            t.SetEnd(vec(points[i+1][0], points[i+1][1]))
            t.SetWidth(mm(width_mm))
            t.SetLayer(pcbnew.B_Cu)
            t.SetNet(net)
            board.Add(t)

    def pad_xy(ref, pad_str):
        pos = loaded_fps[ref].FindPadByNumber(pad_str).GetPosition()
        return (round(pcbnew.ToMM(pos.x), 2), round(pcbnew.ToMM(pos.y), 2))

    # --- 1. +12V Rail (1.5 mm) ---
    pwr_12v = pad_xy("J_PWR", "1")     # (9.00, 5.50)
    d1_cath = pad_xy("D1", "1")        # (9.00, 10.00)
    fan1_12v = pad_xy("J_FAN1", "2")   # (14.00, 8.04)
    fan2_12v = pad_xy("J_FAN2", "2")   # (18.00, 8.04)

    add_track("+12V", [pwr_12v, d1_cath], 1.5)
    add_track("+12V", [(pwr_12v[0], fan1_12v[1]), fan1_12v, fan2_12v], 1.5)

    # --- 2. DRAIN Rail (1.5 mm) ---
    q1_drain = pad_xy("Q1", "2")       # (6.46, 22.00)
    d1_anode = pad_xy("D1", "2")       # (9.00, 17.62)
    fan1_drain = pad_xy("J_FAN1", "1") # (14.00, 5.50)
    fan2_drain = pad_xy("J_FAN2", "1") # (18.00, 5.50)

    add_track("DRAIN", [q1_drain, (q1_drain[0], 2.50)], 1.5)
    add_track("DRAIN", [d1_anode, (q1_drain[0], d1_anode[1])], 1.5)
    add_track("DRAIN", [(q1_drain[0], 2.50), (fan1_drain[0], 2.50), fan1_drain], 1.5)
    add_track("DRAIN", [(fan1_drain[0], 2.50), (fan2_drain[0], 2.50), fan2_drain], 1.5)

    # --- 3. GATE (1.0 mm) ---
    q1_gate = pad_xy("Q1", "1")        # (9.00, 22.00)
    r2_gate = pad_xy("R2", "1")        # (9.00, 28.00)
    r3_gate = pad_xy("R3", "1")        # (9.00, 34.00)

    add_track("GATE", [q1_gate, r2_gate, r3_gate], 1.0)

    # --- 4. PWM_OUT (1.0 mm) ---
    r2_pwm = pad_xy("R2", "2")         # (16.62, 28.00)
    nano_d9 = pad_xy("U1_L", "12")     # (22.50, 31.74)

    add_track("PWM_OUT", [r2_pwm, (19.50, r2_pwm[1]), (19.50, nano_d9[1]), nano_d9], 1.0)

    # --- 5. TACH (1.0 mm) ---
    fan1_tach = pad_xy("J_FAN1", "3")  # (14.00, 10.58)
    d2_raw = pad_xy("D2", "1")         # (12.00, 13.00)
    d2_int = pad_xy("D2", "2")         # (19.62, 13.00)
    nano_d2 = pad_xy("U1_L", "5")      # (22.50, 13.96)

    # J_FAN1(3) to D2(1)
    add_track("TACH_RAW", [fan1_tach, (fan1_tach[0], 12.00), (d2_raw[0], 12.00), d2_raw], 1.0)
    # D2(2) to Nano D2
    add_track("TACH_INT", [d2_int, (d2_int[0], nano_d2[1]), nano_d2], 1.0)

    # --- 6. +5V Rail (1.2 mm) ---
    usb_5v_1 = pad_xy("J_USB", "1")    # (35.00, 47.50)
    usb_5v_2 = pad_xy("J_USB", "2")    # (35.00, 44.96)
    nano_5v = pad_xy("U1_R", "4")      # (37.74, 11.42)
    ntc_5v = pad_xy("J_NTC", "1")      # (41.50, 5.50)

    add_track("+5V", [usb_5v_1, usb_5v_2], 1.2)
    add_track("+5V", [usb_5v_2, (35.00, nano_5v[1]), nano_5v], 1.2)
    # Connect Nano 5V to J_NTC(1) along X=41.50 directly
    add_track("+5V", [nano_5v, (ntc_5v[0], nano_5v[1]), ntc_5v], 1.2)

    # --- 7. NTC_DIV (1.0 mm) ---
    ntc_div = pad_xy("J_NTC", "2")     # (46.58, 5.50)
    r1_div = pad_xy("R1", "1")         # (45.00, 20.00)
    nano_a0 = pad_xy("U1_R", "12")     # (37.74, 31.74)

    # J_NTC(2) down along X=47.50 to clear R1 pads, then into R1(1)
    add_track("NTC_DIV", [ntc_div, (47.50, ntc_div[1]), (47.50, r1_div[1]), r1_div], 1.0)
    # R1(1) down along X=47.50 around R1(2) GND pad to Nano A0
    add_track("NTC_DIV", [r1_div, (47.50, r1_div[1]), (47.50, nano_a0[1]), nano_a0], 1.0)

    # --- 8. Explicit Ground Backbone (1.5 mm) ---
    pwr_gnd = pad_xy("J_PWR", "2")     # (3.92, 5.50)
    q1_gnd = pad_xy("Q1", "3")         # (3.92, 22.00)
    usb_gnd7 = pad_xy("J_USB", "7")    # (27.38, 47.50)
    usb_gnd8 = pad_xy("J_USB", "8")    # (27.38, 44.96)
    nano_l_gnd = pad_xy("U1_L", "4")   # (22.50, 11.42)
    nano_r_gnd = pad_xy("U1_R", "2")   # (37.74, 6.34)

    # Left edge ground bus: J_PWR(2) -> Q1(3)
    add_track("GND", [pwr_gnd, q1_gnd], 1.5)
    # USB GND: Pad 7 -> Pad 8
    add_track("GND", [usb_gnd7, usb_gnd8], 1.5)
    # Nano GND link: U1_L(4) up to Y=6.34 across to U1_R(2)
    add_track("GND", [nano_l_gnd, (25.00, nano_l_gnd[1]), (25.00, nano_r_gnd[1]), nano_r_gnd], 1.2)

    # --- 9. Massive Ground Copper Pour on B.Cu ---
    zone = pcbnew.ZONE(board)
    zone.SetLayer(pcbnew.B_Cu)
    zone.SetNet(nets["GND"])
    zone.SetZoneName("GND_MASSIVE")

    poly = pcbnew.SHAPE_LINE_CHAIN()
    poly.Append(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
    poly.Append(pcbnew.VECTOR2I(mm(49.2), mm(0.8)))
    poly.Append(pcbnew.VECTOR2I(mm(49.2), mm(49.2)))
    poly.Append(pcbnew.VECTOR2I(mm(0.8), mm(49.2)))
    poly.Append(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
    poly.SetClosed(True)
    zone.AddPolygon(poly)

    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    zone.SetThermalReliefGap(mm(0.4))
    zone.SetThermalReliefSpokeWidth(mm(0.6))
    zone.SetLocalClearance(mm(0.5))
    zone.SetMinThickness(mm(0.3))
    board.Add(zone)

    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())

    # --- 10. Attach 3D Models (Portable ${KIPRJMOD} references) ---
    model_paths = {
        'SOCKET_1X15': '${KIPRJMOD}/3dmodels/Connector_PinSocket_2.54mm.3dshapes/PinSocket_1x15_P2.54mm_Vertical.step',
        'SOCKET_2X05': '${KIPRJMOD}/3dmodels/Connector_PinSocket_2.54mm.3dshapes/PinSocket_2x05_P2.54mm_Vertical.step',
        'HEADER_1X03': '${KIPRJMOD}/3dmodels/Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x03_P2.54mm_Vertical.step',
        'TERM_2P_508': '${KIPRJMOD}/3dmodels/TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal.step',
        'TO220_VERT':  '${KIPRJMOD}/3dmodels/Package_TO_SOT_THT.3dshapes/TO-220-3_Vertical.step',
        'DO41_HORIZ':  '${KIPRJMOD}/3dmodels/Diode_THT.3dshapes/D_DO-41_SOD81_P7.62mm_Horizontal.step',
        'R_AXIAL':     '${KIPRJMOD}/3dmodels/Resistor_THT.3dshapes/R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal.step',
    }

    for ref, (alias, _, _, _) in PLACEMENTS.items():
        fp = loaded_fps[ref]
        fp.Models().clear()
        m = pcbnew.FP_3DMODEL()
        m.m_Filename = model_paths[alias]
        if ref == 'J_USB':
            # 2x5 socket mounted on bottom (facing motherboard USB header)
            m.m_Rotation = pcbnew.VECTOR3D(180.0, 0.0, 0.0)
            m.m_Offset = pcbnew.VECTOR3D(0.0, -10.16, -1.6)
        fp.Models().append(m)

    # Attach Arduino Nano 3D model to U1_L (hovering exploded view by default)
    u1_l = loaded_fps['U1_L']
    m_nano = pcbnew.FP_3DMODEL()
    m_nano.m_Filename = '${KIPRJMOD}/3dmodels/Module.3dshapes/arduino_nano.x3d'
    m_nano.m_Rotation = pcbnew.VECTOR3D(0.0, 0.0, 180.0)
    m_nano.m_Offset = pcbnew.VECTOR3D(15.24, -35.56, 22.0)
    u1_l.Models().append(m_nano)

    pcbnew.SaveBoard(output_path, board)
    print(f"[SUCCESS] Board built and saved to: {output_path}")

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "hardware/nas_fan_carrier.kicad_pcb"
    build_board(out)
