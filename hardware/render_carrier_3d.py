#!/usr/bin/env python3
"""
High-Resolution 3D Raytraced Renderer for NAS Fan Controller Carrier Daughterboard v3.0
---------------------------------------------------------------------------------
Generates photorealistic gallery:
1. carrier_exploded_iso.png: Isometric exploded view with hovering Arduino Nano (Z=+24mm)
2. carrier_assembled_iso.png: Isometric assembled view with Arduino Nano plugged in (Z=+11.5mm)
3. carrier_exploded_top.png: Cenital top view showing pin alignment and top-edge routing
4. carrier_daughterboard_bottom.png: Bottom perspective showing 2x5 USB header and copper pour
"""
import os
import shutil
import subprocess
import sys
import pcbnew

WORKSPACE_DIR = os.path.abspath(os.path.dirname(__file__))
REPO_ROOT = os.path.dirname(WORKSPACE_DIR)
PARENT_ARTIFACT_DIR = "/home/reimon/.gemini/antigravity-cli/brain/382add63-61b4-44e9-9ff6-d8ad44a153ec"
LOCAL_ARTIFACT_DIR = "/home/reimon/.gemini/antigravity-cli/brain/69f8bd93-267c-47a3-9951-3d5c75fc5b6c"
RENDERS_DIR = os.path.join(WORKSPACE_DIR, "renders")
PCB_PATH = os.path.join(WORKSPACE_DIR, "nas_fan_carrier.kicad_pcb")

def set_nano_z(board_path, z_height_mm, temp_board_path):
    board = pcbnew.LoadBoard(board_path)
    u1_l = board.FindFootprintByReference("U1_L")
    if not u1_l:
        raise RuntimeError("Footprint U1_L not found")
    
    models = list(u1_l.Models())
    u1_l.Models().clear()
    for m in models:
        new_m = pcbnew.FP_3DMODEL()
        new_m.m_Filename = m.m_Filename
        if "arduino_nano" in m.m_Filename:
            new_m.m_Rotation = pcbnew.VECTOR3D(0.0, 0.0, 180.0)
            new_m.m_Offset = pcbnew.VECTOR3D(15.24, -35.56, z_height_mm)
        else:
            new_m.m_Rotation = m.m_Rotation
            new_m.m_Offset = m.m_Offset
        u1_l.Models().append(new_m)
    pcbnew.SaveBoard(temp_board_path, board)

def render(pcb_file, output_file, args):
    cmd = ["kicad-cli", "pcb", "render", "-D", f"KIPRJMOD={WORKSPACE_DIR}"] + args + ["-o", output_file, pcb_file]
    print(f"[RENDER] Generating {os.path.basename(output_file)}...")
    subprocess.run(cmd, check=True)
    print(f"[SUCCESS] Saved {output_file}")

def main():
    os.makedirs(RENDERS_DIR, exist_ok=True)

    temp_exploded = os.path.join(WORKSPACE_DIR, ".render_exploded.kicad_pcb")
    temp_assembled = os.path.join(WORKSPACE_DIR, ".render_assembled.kicad_pcb")

    try:
        # Prepare boards with distinct Nano Z heights
        print("[PREPARE] Setting up 3D board states in hardware/...")
        set_nano_z(PCB_PATH, 24.0, temp_exploded)
        set_nano_z(PCB_PATH, 11.5, temp_assembled)

        tasks = [
            # 1. Exploded Isometric View
            (
                temp_exploded,
                os.path.join(RENDERS_DIR, "carrier_exploded_iso.png"),
                ["-w", "1920", "-h", "1080", "--rotate", "-45,0,45", "--zoom", "0.75", "--pan", "0,-0.15,0", "--perspective", "--floor", "--quality", "high"]
            ),
            # 2. Assembled Isometric View
            (
                temp_assembled,
                os.path.join(RENDERS_DIR, "carrier_assembled_iso.png"),
                ["-w", "1920", "-h", "1080", "--rotate", "-45,0,45", "--zoom", "0.75", "--pan", "0,-0.15,0", "--perspective", "--floor", "--quality", "high"]
            ),
            # 3. Exploded Top View
            (
                temp_exploded,
                os.path.join(RENDERS_DIR, "carrier_exploded_top.png"),
                ["-w", "1600", "-h", "1600", "--side", "top", "--zoom", "0.85", "--quality", "high"]
            ),
            # 4. Underside Perspective View (Daughterboard USB Header)
            (
                temp_assembled,
                os.path.join(RENDERS_DIR, "carrier_daughterboard_bottom.png"),
                ["-w", "1920", "-h", "1080", "--rotate", "135,0,45", "--zoom", "0.75", "--pan", "0,0.1,0", "--perspective", "--floor", "--quality", "high"]
            ),
        ]

        for pcb, out, args in tasks:
            render(pcb, out, args)
            for art_dir in [PARENT_ARTIFACT_DIR, LOCAL_ARTIFACT_DIR]:
                if os.path.exists(art_dir):
                    art_dest = os.path.join(art_dir, os.path.basename(out))
                    shutil.copy2(out, art_dest)
                    print(f"[ARTIFACT] Synced to {art_dest}")

        print("\n[ALL DONE] All 4 photorealistic renders generated and synced.")
    finally:
        for p in [temp_exploded, temp_assembled]:
            if os.path.exists(p):
                os.remove(p)

if __name__ == "__main__":
    main()
