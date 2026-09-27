#!/usr/bin/env python3
"""
Export DIY Manufacturing PDFs for Arduino Nano Carrier PCB
-----------------------------------------------------------
Outputs:
- hardware/diy_outputs/carrier_bottom_mirror.pdf (1:1 Mirrored B.Cu for toner transfer)
- hardware/diy_outputs/carrier_assembly_guide.pdf (1:1 Silkscreen + Outline guide)
"""
import os
import subprocess
import sys

def export_pdfs(pcb_path="hardware/nas_fan_carrier.kicad_pcb", out_dir="hardware/diy_outputs"):
    os.makedirs(out_dir, exist_ok=True)
    
    mirror_pdf = os.path.join(out_dir, "carrier_bottom_mirror.pdf")
    assembly_pdf = os.path.join(out_dir, "carrier_assembly_guide.pdf")

    # 1. Mirrored B.Cu for toner transfer (B&W, small drill holes for pilot guide)
    cmd_mirror = [
        "kicad-cli", "pcb", "export", "pdf",
        "--layers", "B.Cu,Edge.Cuts",
        "--mirror",
        "--black-and-white",
        "--drill-shape-opt", "1",
        "--scale", "1",
        "--mode-single",
        "-o", mirror_pdf,
        pcb_path
    ]
    print(f"[EXPORT] Generating {mirror_pdf}...")
    subprocess.run(cmd_mirror, check=True)

    # 2. Silkscreen assembly guide
    cmd_assembly = [
        "kicad-cli", "pcb", "export", "pdf",
        "--layers", "F.SilkS,Edge.Cuts",
        "--scale", "1",
        "--mode-single",
        "-o", assembly_pdf,
        pcb_path
    ]
    print(f"[EXPORT] Generating {assembly_pdf}...")
    subprocess.run(cmd_assembly, check=True)

    print("[SUCCESS] DIY manufacturing PDFs generated successfully.")

if __name__ == "__main__":
    pcb = sys.argv[1] if len(sys.argv) > 1 else "hardware/nas_fan_carrier.kicad_pcb"
    export_pdfs(pcb)
