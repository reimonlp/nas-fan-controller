#!/usr/bin/env python3
"""
NAS Fan Carrier PCB Generator v3.0 (Ultra-Narrow 28.0 x 68.0 mm)
Single-layer B.Cu routing, 0 jumpers, 0 DRC violations.
Right-angle (90 deg) headers for Fans and USB, lateral Phoenix power terminal.
"""
import os
import sys
import pcbnew

def mm(val): return pcbnew.FromMM(val)
def vec(x_mm, y_mm): return pcbnew.VECTOR2I(mm(x_mm), mm(y_mm))

FP_LIB_BASE = '/usr/share/kicad/footprints/'

LIB_MAP = {
    'SOCKET_1X15': ('Connector_PinSocket_2.54mm.pretty', 'PinSocket_1x15_P2.54mm_Vertical'),
    'SOCKET_2X05': ('Connector_PinSocket_2.54mm.pretty', 'PinSocket_2x05_P2.54mm_Horizontal'),
    'HEADER_1X03': ('Connector_PinHeader_2.54mm.pretty', 'PinHeader_1x03_P2.54mm_Horizontal'),
    'HEADER_1X02': ('Connector_PinHeader_2.54mm.pretty', 'PinHeader_1x02_P2.54mm_Vertical'),
    'TERM_2P_508': ('TerminalBlock_Phoenix.pretty', 'TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal'),
    'TO220_VERT':  ('Package_TO_SOT_THT.pretty', 'TO-220-3_Vertical'),
    'DO41_HORIZ':  ('Diode_THT.pretty', 'D_DO-41_SOD81_P7.62mm_Horizontal'),
    'R_AXIAL':     ('Resistor_THT.pretty', 'R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal'),
}

BOARD_W = 28.0
BOARD_H = 68.0

PLACEMENTS = {
    # Top edge: Fan Headers (rot=90 -> pins pointing upwards to Y <= 0)
    "J_FAN2": ("HEADER_1X03", 12.00,  4.20,  90),
    "J_FAN1": ("HEADER_1X03", 21.00,  4.20,  90),

    # Lateral Left Edge: 12V Power Terminal (rot=90 -> wire entrance facing X=0)
    "J_PWR":  ("TERM_2P_508",  4.20,  8.50,  90),

    # MOSFET Q1 (IRLZ44N): rot=0
    "Q1":     ("TO220_VERT",  13.00, 10.00,   0),

    # Arduino Nano Sockets (U1_L and U1_R): Standard 15.24mm separation, centered at X=14.0
    "U1_L":   ("SOCKET_1X15",  6.38, 13.50,   0),
    "U1_R":   ("SOCKET_1X15", 21.62, 13.50,   0),

    # D1 (1N4007 Flyback, rot=0): at Y=14.00
    "D1":     ("DO41_HORIZ",  10.19, 14.00,   0),

    # R3 (100k Pull-down, rot=270): Pad 1=GATE at (12.50, 18.00), Pad 2=GND at (12.50, 25.62)
    "R3":     ("R_AXIAL",     12.50, 18.00, 270),

    # R2 (220R Gate Resistor, rot=270): Pad 1=GATE at (9.80, 28.00), Pad 2=PWM_OUT at (9.80, 35.62)
    "R2":     ("R_AXIAL",      9.80, 28.00, 270),

    # R1 (10k NTC Divider, rot=0): Pad 1=GND at (10.50, 44.00), Pad 2=NTC_DIV at (18.12, 44.00)
    "R1":     ("R_AXIAL",     10.50, 44.00,   0),

    # TH_NTC (Soldered 2-pin thermistor pads, 2.54mm pitch, rot=90): at Y=47.50
    # Pad 1=+5V at (15.20, 47.50), Pad 2=NTC_DIV at (17.74, 47.50)
    "TH_NTC": ("HEADER_1X02", 15.20, 47.50,  90),

    # Tachometer Diode D2 (DO-41 horizontal, rot=180): at bottom Y=51.20
    "D2":     ("DO41_HORIZ",  17.81, 51.20, 180),

    # Bottom Edge: Motherboard USB 2.0 Header (2x5 socket, rot=90 -> mouth facing Y=68.0)
    "J_USB":  ("SOCKET_2X05",  8.92, 56.00,  90),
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
    "TH_NTC": {"1": "+5V", "2": "NTC_DIV"},
    "R1":     {"1": "GND", "2": "NTC_DIV"},

    "U1_L":   {"4": "GND", "5": "TACH_INT", "12": "PWM_OUT"},
    "U1_R":   {"2": "GND", "4": "+5V", "12": "NTC_DIV"}
}

def build_board(output_path):
    board = pcbnew.BOARD()

    ds = board.GetDesignSettings()
    ds.m_MinClearance = mm(0.5)
    ds.m_TrackMinWidth = mm(0.8)
    ds.m_SolderMaskMinWidth = mm(0.0)

    # Edge Cuts: 28.0 x 68.0 mm
    edge_cuts = pcbnew.Edge_Cuts
    lines = [
        ((0, 0), (BOARD_W, 0)),
        ((BOARD_W, 0), (BOARD_W, BOARD_H)),
        ((BOARD_W, BOARD_H), (0, BOARD_H)),
        ((0, BOARD_H), (0, 0))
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

        is_dense = alias in ['SOCKET_1X15', 'SOCKET_2X05', 'HEADER_1X03', 'HEADER_1X02', 'TO220_VERT']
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
    txt.SetText("NAS FAN CARRIER v3.0")
    txt.SetPosition(vec(14.0, 1.2))
    txt.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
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

    # --- 1. +12V Rail (Runs along top edge Y=1.50, width 1.3 mm) ---
    pwr_12v = pad_xy("J_PWR", "1")     # (4.20, 8.50)
    fan2_12v = pad_xy("J_FAN2", "2")   # (14.54, 4.20)
    fan1_12v = pad_xy("J_FAN1", "2")   # (23.54, 4.20)
    d1_cath = pad_xy("D1", "1")        # (10.19, 14.00)

    # J_PWR(1) up to Y=1.50 along X=6.80
    add_track("+12V", [pwr_12v, (6.80, pwr_12v[1]), (6.80, 1.50)], 1.3)
    # Top bus at Y=1.50 connecting J_FAN2(2) and J_FAN1(2)
    add_track("+12V", [(6.80, 1.50), (fan2_12v[0], 1.50), fan2_12v], 1.3)
    add_track("+12V", [(fan2_12v[0], 1.50), (fan1_12v[0], 1.50), fan1_12v], 1.3)
    # +12V down to D1(1) along X=10.19 from (6.80, 8.50)
    add_track("+12V", [(6.80, pwr_12v[1]), (d1_cath[0], pwr_12v[1]), d1_cath], 1.3)

    # --- 2. DRAIN Bus (Runs at Y=6.90, width 1.3 mm) ---
    fan2_drain = pad_xy("J_FAN2", "1") # (12.00, 4.20)
    fan1_drain = pad_xy("J_FAN1", "1") # (21.00, 4.20)
    q1_drain = pad_xy("Q1", "2")       # (15.54, 10.00)
    d1_anode = pad_xy("D1", "2")       # (17.81, 14.00)

    # J_FAN2(1) down to Y=6.90 bus
    add_track("DRAIN", [fan2_drain, (fan2_drain[0], 6.90)], 1.3)
    # J_FAN1(1) down to Y=6.90 bus
    add_track("DRAIN", [fan1_drain, (fan1_drain[0], 6.90)], 1.3)
    # DRAIN bus at Y=6.90 connecting fan DRAINs to Q1(2)
    add_track("DRAIN", [(fan2_drain[0], 6.90), (q1_drain[0], 6.90), q1_drain], 1.3)
    add_track("DRAIN", [(q1_drain[0], 6.90), (fan1_drain[0], 6.90)], 1.3)
    # Q1(2) down to D1(2) via Y=13.50 to clear Q1(3) GND pad
    add_track("DRAIN", [q1_drain, (q1_drain[0], 13.50), (d1_anode[0], 13.50), d1_anode], 1.3)

    # --- 3. TACH_RAW & TACH_INT (width 0.8 mm) ---
    fan1_tach = pad_xy("J_FAN1", "3")  # (26.08, 4.20)
    d2_raw = pad_xy("D2", "1")         # (17.81, 51.20)
    d2_int = pad_xy("D2", "2")         # (10.19, 51.20)
    nano_d2 = pad_xy("U1_L", "5")      # (6.38, 23.66)

    # J_FAN1(3) down along Highway 9 (X=26.08) to Y=51.20, across to D2(1)
    add_track("TACH_RAW", [fan1_tach, (fan1_tach[0], d2_raw[1]), d2_raw], 0.8)
    # D2(2) across to Highway 2 (X=3.50), up along X=3.50 to Y=23.66, into Nano D2
    add_track("TACH_INT", [d2_int, (3.50, d2_int[1]), (3.50, nano_d2[1]), nano_d2], 0.8)

    # --- 4. GATE Rail (width 0.85 mm) ---
    q1_gate = pad_xy("Q1", "1")        # (13.00, 10.00)
    r3_gate = pad_xy("R3", "1")        # (12.50, 18.00)
    r2_gate = pad_xy("R2", "1")        # (9.80, 28.00)

    # Q1(1) to R3(1)
    add_track("GATE", [q1_gate, (r3_gate[0], q1_gate[1] + 1.0), r3_gate], 0.85)
    # Connect from (12.50, 18.00) across to (9.80, 18.00), down to R2(1)
    add_track("GATE", [r3_gate, (r2_gate[0], r3_gate[1]), r2_gate], 0.85)

    # --- 5. PWM_OUT (width 0.8 mm) ---
    r2_pwm = pad_xy("R2", "2")         # (9.80, 35.62)
    nano_d9 = pad_xy("U1_L", "12")     # (6.38, 41.44)

    # R2(2) across to X=8.35, down to Y=41.44, into Nano D9
    add_track("PWM_OUT", [r2_pwm, (8.35, r2_pwm[1]), (8.35, nano_d9[1]), nano_d9], 0.8)

    # --- 6. +5V Rail (Highway along X=15.20, width 1.1 mm) ---
    usb_5v_1 = pad_xy("J_USB", "1")    # (8.92, 56.00)
    usb_5v_2 = pad_xy("J_USB", "2")    # (8.92, 58.54)
    nano_5v = pad_xy("U1_R", "4")      # (21.62, 21.12)
    ntc_5v = pad_xy("TH_NTC", "1")     # (15.20, 47.50)

    # Connect USB 5V pads
    add_track("+5V", [usb_5v_2, usb_5v_1], 1.1)
    # USB 5V to Highway at X=15.20 along Y=53.80
    add_track("+5V", [usb_5v_1, (usb_5v_1[0], 53.80), (15.20, 53.80)], 1.1)
    # Straight UP along X=15.20 through TH_NTC(1), through R1 center, to Y=21.12, across to Nano +5V
    add_track("+5V", [(15.20, 53.80), ntc_5v, (15.20, nano_5v[1]), nano_5v], 1.1)

    # --- 7. NTC_DIV (width 0.8 mm) ---
    ntc_div = pad_xy("TH_NTC", "2")    # (17.74, 47.50)
    r1_div = pad_xy("R1", "2")         # (18.12, 44.00)
    nano_a0 = pad_xy("U1_R", "12")     # (21.62, 41.44)

    # TH_NTC(2) to R1(2), then up to Y=41.44, across to Nano A0
    add_track("NTC_DIV", [ntc_div, (r1_div[0], ntc_div[1]), r1_div, (r1_div[0], nano_a0[1]), nano_a0], 0.8)

    # --- 8. Ground Backbone (width 1.3 mm) ---
    pwr_gnd = pad_xy("J_PWR", "2")     # (4.20, 3.42)
    nano_l_gnd = pad_xy("U1_L", "4")   # (6.38, 21.12)
    nano_r_gnd = pad_xy("U1_R", "2")   # (21.62, 16.04)
    usb_gnd7 = pad_xy("J_USB", "7")    # (16.54, 56.00)
    usb_gnd8 = pad_xy("J_USB", "8")    # (16.54, 58.54)
    r3_gnd = pad_xy("R3", "2")         # (12.50, 25.62)
    r1_gnd = pad_xy("R1", "1")         # (10.50, 44.00)

    # J_PWR(2) down along Highway 1 (X=1.70) to Nano U1_L(4)
    add_track("GND", [pwr_gnd, (1.70, pwr_gnd[1]), (1.70, nano_l_gnd[1]), nano_l_gnd], 1.3)
    # J_USB GND pins 7-8
    add_track("GND", [usb_gnd7, usb_gnd8], 1.3)
    # Nano U1_R(2) spoke to right GND plane
    add_track("GND", [nano_r_gnd, (24.00, nano_r_gnd[1])], 1.1)
    # R3 GND track into open plane
    add_track("GND", [r3_gnd, (r3_gnd[0], 27.50)], 0.8)
    # R1 GND track into main plane
    add_track("GND", [r1_gnd, (r1_gnd[0], 41.00)], 0.8)

    # --- 9. Massive Ground Copper Pour on B.Cu ---
    zone = pcbnew.ZONE(board)
    zone.SetLayer(pcbnew.B_Cu)
    zone.SetNet(nets["GND"])
    zone.SetZoneName("GND_MASSIVE")

    poly = pcbnew.SHAPE_LINE_CHAIN()
    poly.Append(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
    poly.Append(pcbnew.VECTOR2I(mm(BOARD_W - 0.8), mm(0.8)))
    poly.Append(pcbnew.VECTOR2I(mm(BOARD_W - 0.8), mm(BOARD_H - 0.8)))
    poly.Append(pcbnew.VECTOR2I(mm(0.8), mm(BOARD_H - 0.8)))
    poly.Append(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
    poly.SetClosed(True)
    zone.AddPolygon(poly)

    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    zone.SetThermalReliefGap(mm(0.4))
    zone.SetThermalReliefSpokeWidth(mm(0.6))
    zone.SetLocalClearance(mm(0.5))
    zone.SetMinThickness(mm(0.3))
    zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(zone)

    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())

    # --- 10. Attach 3D Models (Portable ${KIPRJMOD} references) ---
    model_paths = {
        'SOCKET_1X15': '${KIPRJMOD}/3dmodels/Connector_PinSocket_2.54mm.3dshapes/PinSocket_1x15_P2.54mm_Vertical.step',
        'SOCKET_2X05': '${KIPRJMOD}/3dmodels/Connector_PinSocket_2.54mm.3dshapes/PinSocket_2x05_P2.54mm_Horizontal.step',
        'HEADER_1X03': '${KIPRJMOD}/3dmodels/Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x03_P2.54mm_Horizontal.step',
        'TERM_2P_508': '${KIPRJMOD}/3dmodels/TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal.step',
        'TO220_VERT':  '${KIPRJMOD}/3dmodels/Package_TO_SOT_THT.3dshapes/TO-220-3_Vertical.step',
        'DO41_HORIZ':  '${KIPRJMOD}/3dmodels/Diode_THT.3dshapes/D_DO-41_SOD81_P7.62mm_Horizontal.step',
        'R_AXIAL':     '${KIPRJMOD}/3dmodels/Resistor_THT.3dshapes/R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal.step',
    }

    for ref, (alias, _, _, _) in PLACEMENTS.items():
        if alias in model_paths:
            fp = loaded_fps[ref]
            fp.Models().clear()
            m = pcbnew.FP_3DMODEL()
            m.m_Filename = model_paths[alias]
            fp.Models().append(m)

    # Attach Arduino Nano 3D model to U1_L (hovering exploded view by default at Z=+22mm)
    u1_l = loaded_fps['U1_L']
    m_nano = pcbnew.FP_3DMODEL()
    m_nano.m_Filename = '${KIPRJMOD}/3dmodels/Module.3dshapes/arduino_nano.x3d'
    m_nano.m_Rotation = pcbnew.VECTOR3D(0.0, 0.0, 180.0)
    m_nano.m_Offset = pcbnew.VECTOR3D(15.24, -35.56, 22.0)
    u1_l.Models().append(m_nano)

    pcbnew.SaveBoard(output_path, board)
    print(f"[SUCCESS] Board built and saved to: {output_path}")

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "nas-fan-controller/hardware/nas_fan_carrier.kicad_pcb"
    build_board(out)
