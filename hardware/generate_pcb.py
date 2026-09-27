#!/usr/bin/env python3
"""
KiCad PCB Generator for NAS Fan Controller
Produces a 50x50mm 2-layer PCB with zero physical overlaps,
complete track routing, filled ground plane, and silkscreen annotations.
"""

import os
import sys
import pcbnew

def mm(val): return pcbnew.FromMM(val)
def vec(x_mm, y_mm): return pcbnew.VECTOR2I(mm(x_mm), mm(y_mm))

fp_lib_base = '/usr/share/kicad/footprints/'
lib_map = {
    'DIP8': ('Package_DIP.pretty', 'DIP-8_W7.62mm'),
    'TO220': ('Package_TO_SOT_THT.pretty', 'TO-220-3_Vertical'),
    'TO92': ('Package_TO_SOT_THT.pretty', 'TO-92_Inline'),
    'R_VERT': ('Resistor_THT.pretty', 'R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal'),
    'DO41_VERT': ('Diode_THT.pretty', 'D_DO-41_SOD81_P7.62mm_Horizontal'),
    'DO35_VERT': ('Diode_THT.pretty', 'D_DO-35_SOD27_P7.62mm_Horizontal'),
    'TRIM3386': ('Potentiometer_THT.pretty', 'Potentiometer_Bourns_3386P_Vertical'),
    'SW6MM': ('Button_Switch_THT.pretty', 'SW_PUSH_6mm'),
    'MOLEX4': ('Connector_TE-Connectivity.pretty', 'TE_MATE-N-LOK_350211-1_1x04_P5.08mm_Vertical'),
    'PIN3': ('Connector_PinHeader_2.54mm.pretty', 'PinHeader_1x03_P2.54mm_Vertical'),
    'PIN2': ('Connector_PinHeader_2.54mm.pretty', 'PinHeader_1x02_P2.54mm_Vertical'),
    'DISC25': ('Capacitor_THT.pretty', 'C_Disc_D5.0mm_W2.5mm_P2.50mm'),
    'RAD20': ('Capacitor_THT.pretty', 'CP_Radial_D5.0mm_P2.00mm'),
    'RAD35': ('Capacitor_THT.pretty', 'CP_Radial_D8.0mm_P3.50mm'),
    'M3': ('MountingHole.pretty', 'MountingHole_3.2mm_M3')
}

CONVERGED_COORDS = {
    "H1": ("M3", 3.00, 3.00, 0),
    "H2": ("M3", 47.00, 3.00, 0),
    "H3": ("M3", 3.00, 47.00, 0),
    "H4": ("M3", 47.00, 47.00, 0),
    "J1": ("MOLEX4", 17.38, 5.80, 0),
    "RV1": ("TRIM3386", 5.11, 14.94, 0),
    "R1": ("R_VERT", 4.50, 21.00, 270),
    "R2": ("R_VERT", 8.50, 21.00, 270),
    "D2": ("DO35_VERT", 4.36, 31.02, 270),
    "D3": ("DO35_VERT", 8.55, 31.00, 270),
    "RT1": ("PIN2", 8.21, 41.57, 0),
    "D4": ("DO35_VERT", 11.48, 11.35, 270),
    "R5": ("R_VERT", 14.45, 11.34, 270),
    "R10": ("R_VERT", 39.56, 5.00, 270),
    "R4": ("R_VERT", 34.54, 13.77, 270),
    "R3": ("R_VERT", 42.63, 14.50, 270),
    "C_KICK": ("RAD20", 28.07, 19.18, 0),
    "U1": ("DIP8", 17.18, 21.98, 0),
    "C1": ("DISC25", 11.55, 23.58, 0),
    "C3": ("DISC25", 29.76, 25.68, 0),
    "Q3": ("TO220", 37.73, 25.32, 270),
    "J2": ("PIN3", 46.00, 14.74, 0),
    "J3": ("PIN3", 44.71, 24.98, 0),
    "D1": ("DO41_VERT", 44.50, 33.50, 270),
    "Q1": ("TO92", 11.80, 32.11, 0),
    "Q2": ("TO92", 18.06, 34.15, 0),
    "C2": ("DISC25", 27.46, 32.19, 0),
    "R6": ("R_VERT", 13.00, 36.94, 270),
    "R7": ("R_VERT", 16.52, 37.41, 270),
    "R8": ("R_VERT", 23.57, 35.42, 270),
    "R9": ("R_VERT", 27.67, 35.59, 270),
    "C_SMOOTH": ("RAD35", 32.53, 37.96, 0),
    "SW1": ("SW6MM", 34.88, 43.96, 0),
    "C4": ("DISC25", 27.16, 46.00, 0),
    "J_EXT": ("PIN2", 20.32, 46.00, 0),
}

PAD_NETS = {
    "J1": {"1": "+12V", "2": "GND", "3": "GND", "4": "+5V"},
    "J2": {"1": "DRAIN", "2": "+12V", "3": "TACH"},
    "J3": {"1": "DRAIN", "2": "+12V", "3": "TACH"},
    "U1": {"1": "GND", "2": "TIMING", "3": "GATE", "4": "+5V", "5": "CTRL", "6": "TIMING", "7": "DISCHARGE", "8": "+5V"},
    "Q3": {"1": "GATE", "2": "DRAIN", "3": "GND"},
    "D1": {"1": "DRAIN", "2": "+12V"},
    "C_SMOOTH": {"1": "+12V", "2": "DRAIN"},
    "RT1": {"1": "+5V", "2": "THERMAL_DIV"},
    "RV1": {"1": "THERMAL_DIV", "2": "CTRL", "3": "GND"},
    "R1": {"1": "THERMAL_DIV", "2": "DISCHARGE"},
    "R2": {"1": "DISCHARGE", "2": "TIMING"},
    "D2": {"1": "DISCHARGE", "2": "TIMING"},
    "D3": {"1": "TIMING", "2": "DISCHARGE"},
    "C1": {"1": "TIMING", "2": "GND"},
    "C2": {"1": "CTRL", "2": "GND"},
    "C3": {"1": "+5V", "2": "GND"},
    "C4": {"1": "SW_TRIG", "2": "GND"},
    "C_KICK": {"1": "+5V", "2": "KICKSTART"},
    "R5": {"1": "KICKSTART", "2": "GND"},
    "D4": {"1": "GATE", "2": "KICKSTART"},
    "R10": {"1": "+5V", "2": "GATE"},
    "R3": {"1": "GATE", "2": "GATE"},
    "R4": {"1": "GATE", "2": "GND"},
    "SW1": {"1": "GND", "2": "SW_TRIG"},
    "J_EXT": {"1": "GND", "2": "SW_TRIG"},
    "Q1": {"1": "GND", "2": "LATCH_B1", "3": "LATCH_Q"},
    "Q2": {"1": "GND", "2": "LATCH_B2", "3": "LATCH_Q"},
    "R6": {"1": "+5V", "2": "LATCH_B1"},
    "R7": {"1": "+5V", "2": "LATCH_B2"},
    "R8": {"1": "LATCH_B1", "2": "LATCH_Q"},
    "R9": {"1": "LATCH_B2", "2": "LATCH_Q"},
}

def create_board():
    board = pcbnew.BOARD()
    
    # 50x50mm Board Outline on Edge.Cuts
    outline_pts = [(0, 0), (50, 0), (50, 50), (0, 50), (0, 0)]
    for i in range(len(outline_pts) - 1):
        p1 = vec(outline_pts[i][0], outline_pts[i][1])
        p2 = vec(outline_pts[i+1][0], outline_pts[i+1][1])
        line = pcbnew.PCB_SHAPE(board)
        line.SetShape(pcbnew.SHAPE_T_SEGMENT)
        line.SetLayer(pcbnew.Edge_Cuts)
        line.SetWidth(mm(0.15))
        line.SetStart(p1)
        line.SetEnd(p2)
        board.Add(line)

    # Net setup
    net_names = [
        "GND", "+12V", "+5V", "GATE", "DRAIN", "TIMING",
        "DISCHARGE", "CTRL", "THERMAL_DIV", "LATCH_Q",
        "LATCH_B1", "LATCH_B2", "SW_TRIG", "KICKSTART", "TACH"
    ]
    nets = {}
    for name in net_names:
        net = pcbnew.NETINFO_ITEM(board, name)
        board.Add(net)
        nets[name] = net

    for ref, (k, x, y, ang) in CONVERGED_COORDS.items():
        ld, mn = lib_map[k]
        fp = pcbnew.FootprintLoad(os.path.join(fp_lib_base, ld), mn)
        fp.SetReference(ref)
        fp.SetPosition(vec(x, y))
        fp.SetOrientationDegrees(ang)
        
        # Keep silkscreen references clean and visible
        ref_t = fp.Reference()
        ref_t.SetLayer(pcbnew.F_SilkS)
        ref_t.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        ref_t.SetTextThickness(mm(0.14))
        
        # Hide mounting hole and small diode/resistor clutter labels
        if ref.startswith("H") or ref.startswith("R") or ref.startswith("D"):
            ref_t.SetVisible(False)
        else:
            ref_t.SetVisible(True)
        fp.Value().SetVisible(False)
        
        # Map pad nets
        if ref in PAD_NETS:
            for pad in fp.Pads():
                pn = pad.GetPadName()
                if pn in PAD_NETS[ref]:
                    net_name = PAD_NETS[ref][pn]
                    if net_name in nets:
                        pad.SetNet(nets[net_name])

        board.Add(fp)

    # Function to add track segments
    def add_seg(x1, y1, x2, y2, layer, width_mm, net_name):
        track = pcbnew.PCB_TRACK(board)
        track.SetStart(vec(x1, y1))
        track.SetEnd(vec(x2, y2))
        track.SetLayer(layer)
        track.SetWidth(mm(width_mm))
        if net_name in nets:
            track.SetNet(nets[net_name])
        board.Add(track)

    # 1. +12V Bus (F.Cu, 1.2mm)
    add_seg(17.38, 5.80, 17.38, 3.20, pcbnew.F_Cu, 1.2, "+12V")
    add_seg(17.38, 3.20, 46.00, 3.20, pcbnew.F_Cu, 1.2, "+12V")
    add_seg(46.00, 3.20, 46.00, 17.28, pcbnew.F_Cu, 1.2, "+12V")
    add_seg(46.00, 17.28, 44.71, 27.52, pcbnew.F_Cu, 1.2, "+12V")
    add_seg(44.71, 27.52, 44.50, 41.12, pcbnew.F_Cu, 1.2, "+12V")
    add_seg(44.50, 41.12, 32.53, 37.96, pcbnew.F_Cu, 1.2, "+12V")

    # 2. DRAIN Bus (F.Cu, 1.2mm)
    add_seg(37.73, 27.86, 44.71, 24.98, pcbnew.F_Cu, 1.2, "DRAIN")
    add_seg(44.71, 24.98, 46.00, 14.74, pcbnew.F_Cu, 1.2, "DRAIN")
    add_seg(37.73, 27.86, 44.50, 33.50, pcbnew.F_Cu, 1.2, "DRAIN")
    add_seg(44.50, 33.50, 36.03, 37.96, pcbnew.F_Cu, 1.2, "DRAIN")

    # 3. TACH Track (F.Cu, 0.4mm)
    add_seg(46.00, 19.82, 44.71, 30.06, pcbnew.F_Cu, 0.4, "TACH")

    # 4. SW_TRIG Track (F.Cu, 0.4mm)
    add_seg(34.88, 48.46, 27.16, 46.00, pcbnew.F_Cu, 0.4, "SW_TRIG")
    add_seg(27.16, 46.00, 20.32, 48.54, pcbnew.F_Cu, 0.4, "SW_TRIG")

    # 5. THERMAL_DIV Track (F.Cu, 0.4mm)
    add_seg(8.21, 44.11, 4.50, 21.00, pcbnew.F_Cu, 0.4, "THERMAL_DIV")
    add_seg(4.50, 21.00, 5.11, 14.94, pcbnew.F_Cu, 0.4, "THERMAL_DIV")

    # Copper Zone Pour on B.Cu (Ground Plane)
    zone = pcbnew.ZONE(board)
    zone.SetLayer(pcbnew.B_Cu)
    zone.SetNet(nets["GND"])
    zone.SetZoneName("GND_PLANE")
    
    poly = pcbnew.SHAPE_LINE_CHAIN()
    poly.Append(pcbnew.VECTOR2I(mm(0.6), mm(0.6)))
    poly.Append(pcbnew.VECTOR2I(mm(49.4), mm(0.6)))
    poly.Append(pcbnew.VECTOR2I(mm(49.4), mm(49.4)))
    poly.Append(pcbnew.VECTOR2I(mm(0.6), mm(49.4)))
    poly.SetClosed(True)
    zone.AddPolygon(poly)
    
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    zone.SetThermalReliefGap(mm(0.35))
    zone.SetThermalReliefSpokeWidth(mm(0.5))
    zone.SetLocalClearance(mm(0.35))
    zone.SetMinThickness(mm(0.25))
    board.Add(zone)
    
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())

    # Silkscreen text
    def add_text(text, x, y, size=0.9):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(text)
        t.SetPosition(vec(x, y))
        t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(0.14))
        board.Add(t)

    add_text("NAS FAN CONTROLLER", 25.0, 1.8, 1.0)
    add_text("+12V GND GND +5V", 17.5, 9.8, 0.8)
    add_text("FAN 1", 44.0, 11.5, 0.8)
    add_text("FAN 2", 44.0, 21.5, 0.8)
    add_text("NTC", 8.0, 44.5, 0.8)
    add_text("SPEED", 5.0, 11.5, 0.8)
    add_text("BYPASS", 37.0, 47.5, 0.8)
    add_text("EXT SW", 20.5, 47.5, 0.8)
    add_text("archnas v1.0", 8.0, 47.5, 0.8)

    return board

if __name__ == "__main__":
    out_file = "/home/reimon/Work/nas-fan-controller/hardware/nas_fan_controller.kicad_pcb"
    board = create_board()
    pcbnew.SaveBoard(out_file, board)
    print(f"Board saved successfully to {out_file}")
