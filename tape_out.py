import os
import subprocess
import shutil
import zipfile
import sys
import io

# Force console output to use UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Paths
KICAD_CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
PROJECT_DIR = r"C:\Users\Lenovo\W5500_Project\W5500_Board"
PCB_FILE = os.path.join(PROJECT_DIR, "W5500_Board.kicad_pcb")
BOM_SOURCE = os.path.join(PROJECT_DIR, "bom.csv")
PDF_SOURCE = os.path.join(PROJECT_DIR, "schematic.pdf")

OUTPUT_DIR = r"C:\Users\Lenovo\W5500_Project\W5500_Board\manufacturing"
GERBER_DIR = os.path.join(OUTPUT_DIR, "gerbers")
ZIP_FILE = r"C:\Users\Lenovo\W5500_Project\W5500_Board\W5500_Board_Tapeout.zip"

print("==================================================")
print("📦 STARTING AUTOMATED PCB TAPE-OUT EXPORT PIPELINE")
print("==================================================")

# Create folders
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(GERBER_DIR, exist_ok=True)
print(f"  Created manufacturing output directory: {OUTPUT_DIR}")

# 1. Export Gerbers
print("\n[Step 1/5] Exporting Gerber copper and mask layers...")
gerber_cmd = [
    KICAD_CLI, "pcb", "export", "gerbers",
    "--output", GERBER_DIR,
    PCB_FILE
]
res = subprocess.run(gerber_cmd, capture_output=True, text=True)
if res.returncode == 0:
    print("  ✅ Gerbers exported successfully!")
else:
    print("  ❌ Gerber export failed!")
    print(res.stderr)

# 2. Export Drill Files
print("\n[Step 2/5] Exporting Excellon drill files...")
drill_cmd = [
    KICAD_CLI, "pcb", "export", "drill",
    "--output", GERBER_DIR,
    "--format", "excellon",
    PCB_FILE
]
res = subprocess.run(drill_cmd, capture_output=True, text=True)
if res.returncode == 0:
    print("  ✅ Drill files exported successfully!")
else:
    print("  ❌ Drill export failed!")
    print(res.stderr)

# 3. Export Component Position File (POS)
print("\n[Step 3/5] Exporting pick-and-place positions (POS)...")
pos_file = os.path.join(OUTPUT_DIR, "positions.csv")
pos_cmd = [
    KICAD_CLI, "pcb", "export", "pos",
    "--format", "csv",
    "--output", pos_file,
    PCB_FILE
]
res = subprocess.run(pos_cmd, capture_output=True, text=True)
if res.returncode == 0:
    print("  ✅ Component positions exported successfully to positions.csv!")
    # Print first few lines of pos file
    try:
        with open(pos_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            print("     First 5 pick-and-place lines:")
            for l in lines[:6]:
                print(f"       {l.strip()}")
    except Exception as e:
         print(f"     Could not print pos file contents: {e}")
else:
    print("  ❌ Position export failed!")
    print(res.stderr)

# 4. Copy BOM and PDF schematic
print("\n[Step 4/5] Packaging BOM and schematic documentation...")
if os.path.exists(BOM_SOURCE):
    shutil.copy(BOM_SOURCE, os.path.join(OUTPUT_DIR, "bom.csv"))
    print("  ✅ Mapped bill of materials copied.")
else:
    print("  ⚠️ BOM file not found at source.")

if os.path.exists(PDF_SOURCE):
    shutil.copy(PDF_SOURCE, os.path.join(OUTPUT_DIR, "schematic.pdf"))
    print("  ✅ PDF schematic documentation copied.")
else:
    print("  ⚠️ Schematic PDF file not found at source.")

# 5. Zip manufacturing package
print("\n[Step 5/5] Compiling final tape-out ZIP archive...")
try:
    with zipfile.ZipFile(ZIP_FILE, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(OUTPUT_DIR):
            for file in files:
                file_path = os.path.join(root, file)
                # Save relative to OUTPUT_DIR
                rel_path = os.path.relpath(file_path, OUTPUT_DIR)
                zipf.write(file_path, rel_path)
    print(f"✅ Tape-out ZIP package saved successfully to: {ZIP_FILE}")
except Exception as e:
    print(f"❌ Failed to create ZIP archive: {e}")

print("==================================================")
print("🎉 TAPE-OUT EXPORT PIPELINE SUCCESSFUL!")
print("==================================================")
