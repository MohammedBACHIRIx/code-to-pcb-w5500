import os
import re
import sys
import io

# Force UTF-8 encoding for stdout/stderr
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import pcbnew

# Paths
NETLIST_FILE = r"C:\Users\Lenovo\W5500_Project\W5500_Board\W5500_Board.net"
PCB_FILE = r"C:\Users\Lenovo\W5500_Project\W5500_Board\W5500_Board.kicad_pcb"
FOOTPRINT_DIR = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"

print("==================================================")
print("🛠️ STARTING AUTOMATED PCB COMPONENT PLACER")
print("==================================================")

# Step 1: Parse the netlist S-expression
print("\n[Step 1/5] Parsing netlist for component and net mappings...")
if not os.path.exists(NETLIST_FILE):
    print(f"❌ Netlist file not found at {NETLIST_FILE}")
    sys.exit(1)

with open(NETLIST_FILE, 'r', encoding='utf-8') as f:
    content = f.read()

# Extract components
comp_blocks = content.split('(comp ')
components = {}
for block in comp_blocks[1:]:
    ref_match = re.search(r'\(ref\s+"([^"]+)"\)', block)
    val_match = re.search(r'\(value\s+"([^"]*)"\)', block)
    fp_match = re.search(r'\(footprint\s+"([^"]*)"\)', block)
    if ref_match and fp_match:
        ref = ref_match.group(1)
        val = val_match.group(1) if val_match else ""
        fp = fp_match.group(1)
        components[ref] = {
            'value': val,
            'footprint': fp
        }

print(f"  Parsed {len(components)} components from netlist.")

# Extract nets
net_blocks = content.split('(net ')
nets = {}
for block in net_blocks[1:]:
    name_match = re.search(r'\(name\s+"([^"]+)"\)', block)
    if name_match:
        net_name = name_match.group(1)
        nodes = re.findall(r'\(node\s+\(ref\s+"([^"]+)"\)\s+\(pin\s+"([^"]+)"\)', block)
        nets[net_name] = nodes

print(f"  Parsed {len(nets)} nets from netlist.")

# Step 2: Initialize PCB Board
print("\n[Step 2/5] Initializing PCB Board...")
board = pcbnew.BOARD()

# Add nets to the board
netinfo_items = {}
for net_name in nets.keys():
    net = pcbnew.NETINFO_ITEM(board, net_name)
    board.Add(net)
    netinfo_items[net_name] = net
print(f"  Added {len(netinfo_items)} nets to the PCB database.")

# Step 3: Instantiate Footprints and Connect Pads to Nets
print("\n[Step 3/5] Instantiating footprints and assigning net connections...")
board_components = {}

# Map footprints
for ref, info in components.items():
    fp_string = info['footprint']
    parts = fp_string.split(":")
    if len(parts) != 2:
        print(f"  ⚠️ Invalid footprint format for {ref}: {fp_string}")
        continue
    lib, fp_name = parts
    lib_path = os.path.join(FOOTPRINT_DIR, f"{lib}.pretty")
    
    if not os.path.exists(lib_path):
        print(f"  ⚠️ Footprint library not found: {lib_path}")
        continue
        
    try:
        fp = pcbnew.FootprintLoad(lib_path, fp_name)
        if not fp:
            print(f"  ❌ Failed to load footprint {fp_name} from {lib}")
            continue
            
        fp.SetReference(ref)
        fp.SetValue(info['value'])
        board.Add(fp)
        board_components[ref] = fp
    except Exception as e:
        print(f"  ❌ Error instantiating {ref} ({fp_name}): {e}")

print(f"  Successfully loaded and added {len(board_components)} footprints to the board.")

# Map pad nets based on netlist nodes
connected_pads = 0
for net_name, nodes in nets.items():
    net_item = netinfo_items[net_name]
    for ref, pin_num in nodes:
        if ref in board_components:
            fp = board_components[ref]
            # Find pad by pin number
            for pad in fp.Pads():
                if pad.GetNumber() == pin_num:
                    pad.SetNet(net_item)
                    connected_pads += 1
                    break

print(f"  Connected {connected_pads} footprint pads to their respective electrical nets.")

# Step 4: Execute Algorithmic Component Placement
print("\n[Step 4/5] Running placement algorithm (Grid + Decoupling proximity rules)...")

# Base scale: 1 mm = 1,000,000 internal units (nanometers)
MM_SCALE = 1000000

# Helper to place at mm coordinates
def place_at(fp, x_mm, y_mm, rotation_deg=0):
    pos = pcbnew.VECTOR2I(int(x_mm * MM_SCALE), int(y_mm * MM_SCALE))
    fp.SetPosition(pos)
    if rotation_deg != 0:
        angle = pcbnew.EDA_ANGLE(rotation_deg, pcbnew.DEGREES_T)
        fp.SetOrientation(angle)

# Core coordinates
w5500_x, w5500_y = 150.0, 100.0

# Place core ICs and connectors
if "U2" in board_components:
    place_at(board_components["U2"], w5500_x, w5500_y, 0) # W5500
    print(f"  Placed W5500 (U2) at ({w5500_x}, {w5500_y}) mm")
if "J1" in board_components:
    place_at(board_components["J1"], w5500_x + 45.0, w5500_y, 180) # RJ45 facing right
    print(f"  Placed RJ45 MagJack (J1) at ({w5500_x + 45.0}, {w5500_y}) mm")
if "J2" in board_components:
    place_at(board_components["J2"], w5500_x - 50.0, w5500_y, 0) # Host Interface
    print(f"  Placed Host Connector (J2) at ({w5500_x - 50.0}, {w5500_y}) mm")
if "U1" in board_components:
    place_at(board_components["U1"], w5500_x - 22.0, w5500_y - 25.0, 0) # DCDC Mornsun
    print(f"  Placed Mornsun Isolated DCDC (U1) at ({w5500_x - 22.0}, {w5500_y - 25.0}) mm")
if "U3" in board_components:
    place_at(board_components["U3"], w5500_x - 25.0, w5500_y - 10.0, 90) # SPI Isolator (rotated)
    print(f"  Placed SPI Isolator (U3) at ({w5500_x - 25.0}, {w5500_y - 10.0}) mm")
if "U4" in board_components:
    place_at(board_components["U4"], w5500_x - 25.0, w5500_y + 10.0, 90) # Control Isolator (rotated)
    print(f"  Placed Control Isolator (U4) at ({w5500_x - 25.0}, {w5500_y + 10.0}) mm")
if "U5" in board_components:
    place_at(board_components["U5"], w5500_x - 45.0, w5500_y - 20.0, 90) # Host LDO
    print(f"  Placed Host LDO (U5) at ({w5500_x - 45.0}, {w5500_y - 20.0}) mm")
if "U6" in board_components:
    place_at(board_components["U6"], w5500_x - 5.0, w5500_y - 20.0, 90) # Isolated LDO
    print(f"  Placed Isolated LDO (U6) at ({w5500_x - 5.0}, {w5500_y - 20.0}) mm")
if "Y1" in board_components:
    place_at(board_components["Y1"], w5500_x + 18.0, w5500_y - 18.0, 0) # Crystal
    print(f"  Placed 25MHz Crystal (Y1) close to W5500 oscillator pins")

# 1. Cluster W5500 Bypass Capacitors (C10 to C16) exactly 1.5mm from supply pins
# Mapping bypass capacitors to target W5500 supply pins
bypass_map = {
    "C10": "4",   # AVDD
    "C11": "8",   # AVDD
    "C12": "11",  # AVDD
    "C13": "15",  # AVDD
    "C14": "17",  # AVDD
    "C15": "21",  # AVDD
    "C16": "28"   # VDD
}

u2_fp = board_components.get("U2")
if u2_fp:
    print("\n  Placing W5500 bypass capacitors (1.5mm placement radius):")
    for cap_ref, pin_num in bypass_map.items():
        cap_fp = board_components.get(cap_ref)
        if cap_fp:
            # Find the target pad on W5500
            target_pad = None
            for pad in u2_fp.Pads():
                if pad.GetNumber() == pin_num:
                    target_pad = pad
                    break
            
            if target_pad:
                pad_pos = target_pad.GetPosition()
                # Place cap 1.5mm directly to the left (X direction)
                offset_x = -int(1.5 * MM_SCALE)
                cap_pos = pcbnew.VECTOR2I(pad_pos.x + offset_x, pad_pos.y)
                cap_fp.SetPosition(cap_pos)
                print(f"    Placed {cap_ref} 1.5mm from U2 Pin {pin_num} (Pos: {cap_pos.x/MM_SCALE:.2f}, {cap_pos.y/MM_SCALE:.2f} mm)")

# 2. Place LDO and Isolator Decoupling Capacitors near their pins
def place_near_pin(cap_ref, parent_ref, pin_num, offset_x_mm, offset_y_mm):
    cap_fp = board_components.get(cap_ref)
    parent_fp = board_components.get(parent_ref)
    if cap_fp and parent_fp:
        for pad in parent_fp.Pads():
            if pad.GetNumber() == pin_num:
                pad_pos = pad.GetPosition()
                cap_pos = pcbnew.VECTOR2I(pad_pos.x + int(offset_x_mm * MM_SCALE), pad_pos.y + int(offset_y_mm * MM_SCALE))
                cap_fp.SetPosition(cap_pos)
                print(f"    Placed {cap_ref} near {parent_ref} Pin {pin_num}")
                break

print("\n  Placing regulator and isolator bypass capacitors:")
place_near_pin("C2", "U5", "3", 0.0, -2.5) # Host LDO Input Cap
place_near_pin("C3", "U5", "2", 0.0, 2.5)  # Host LDO Output Cap
place_near_pin("C4", "U6", "3", 0.0, -2.5) # Isolated LDO Input Cap
place_near_pin("C5", "U6", "2", 0.0, 2.5)  # Isolated LDO Output Cap
place_near_pin("C6", "U3", "1", -2.0, 0.0)  # U3 VDD1 Cap
place_near_pin("C7", "U3", "16", 2.0, 0.0)  # U3 VDD2 Cap
place_near_pin("C8", "U4", "1", -2.0, 0.0)  # U4 VDD1 Cap
place_near_pin("C9", "U4", "16", 2.0, 0.0)  # U4 VDD2 Cap

# Place rest of components (resistors, caps) at a grid offset
print("\n  Placing remaining passives at default offsets...")
x_offset = 105.0
y_offset = 135.0
col = 0
for ref, fp in sorted(board_components.items()):
    # Skip placed ones
    if ref in ["U2", "J1", "J2", "U1", "U3", "U4", "U5", "U6", "Y1"] or ref in bypass_map.keys() or ref in ["C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9"]:
        continue
    # Position
    place_at(fp, x_offset + (col * 8.0), y_offset, 0)
    col += 1
    if col >= 10:
        col = 0
        y_offset += 10.0

# Step 5: Save PCB file
print("\n[Step 5/5] Saving PCB Board file...")
pcbnew.SaveBoard(PCB_FILE, board)
print(f"✅ PCB Board saved successfully to: {PCB_FILE}")
print("==================================================")
