import os
import sys
import io

# Force console output to use UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import pcbnew

PCB_FILE = r"C:\Users\Lenovo\W5500_Project\W5500_Board\W5500_Board.kicad_pcb"

print("==================================================")
print("🛣️ STARTING AUTOMATED PCB POINT-TO-POINT ROUTER")
print("==================================================")

if not os.path.exists(PCB_FILE):
    print(f"❌ Board file not found at {PCB_FILE}")
    sys.exit(1)

board = pcbnew.LoadBoard(PCB_FILE)
print(f"  Loaded board: {PCB_FILE}")

# Helper function to route a track between two pads
def route_pads(ref1, pin1, ref2, pin2, net_name, width_mm=0.25, layer_name="F.Cu"):
    fp1 = board.FindFootprintByReference(ref1)
    fp2 = board.FindFootprintByReference(ref2)
    if not fp1 or not fp2:
        print(f"  ⚠️ Footprint not found: {ref1} or {ref2}")
        return False
        
    pad1 = None
    pad2 = None
    for p in fp1.Pads():
        if p.GetNumber() == pin1:
            pad1 = p
            break
    for p in fp2.Pads():
        if p.GetNumber() == pin2:
            pad2 = p
            break
            
    if not pad1 or not pad2:
        print(f"  ⚠️ Pin not found: {ref1} pin {pin1} or {ref2} pin {pin2}")
        return False
        
    pos1 = pad1.GetPosition()
    pos2 = pad2.GetPosition()
    
    # Get net info
    net = board.FindNet(net_name)
    net_code = net.GetNetCode() if net else 0
    
    # Create the track segment
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(pos1)
    track.SetEnd(pos2)
    track.SetWidth(int(width_mm * 1000000)) # mm to nm
    track.SetLayer(board.GetLayerID(layer_name))
    
    if net:
        track.SetNetCode(net_code)
        
    board.Add(track)
    print(f"    Routed {ref1}.{pin1} -> {ref2}.{pin2} on layer {layer_name} (Net: {net_name}, Width: {width_mm}mm)")
    return True

# 1. Route Differential Ethernet TX/RX Pairs to MagJack (J1)
print("\n[Step 1/4] Routing differential Ethernet TX/RX pairs...")
# TXP: W5500 pin 2 -> J1 pin 1
route_pads("U2", "2", "J1", "1", "TXP", width_mm=0.3)
# TXN: W5500 pin 1 -> J1 pin 2
route_pads("U2", "1", "J1", "2", "TXN", width_mm=0.3)
# RXP: W5500 pin 6 -> J1 pin 3
route_pads("U2", "6", "J1", "3", "RXP", width_mm=0.3)
# RXN: W5500 pin 5 -> J1 pin 6
route_pads("U2", "5", "J1", "6", "RXN", width_mm=0.3)

# 2. Route Crystal Oscillator Traces (Y1)
print("\n[Step 2/4] Routing 25MHz Crystal Oscillator tracks...")
# XI: U2 pin 30 -> Y1 pin 1
route_pads("U2", "30", "Y1", "1", "N$1", width_mm=0.2)
# XO: U2 pin 31 -> Y1 pin 2
route_pads("U2", "31", "Y1", "2", "N$2", width_mm=0.2)
# Crystal Load Caps:
# C21 pin 1 to Y1 pin 1
route_pads("C21", "1", "Y1", "1", "N$1", width_mm=0.2)
# C22 pin 1 to Y1 pin 2
route_pads("C22", "1", "Y1", "2", "N$2", width_mm=0.2)
# C21/C22 ground returns (to U2 GND pin 29)
route_pads("C21", "2", "U2", "29", "ISO_GND", width_mm=0.25)
# R2 Crystal Bias feedback:
route_pads("R2", "1", "Y1", "1", "N$1", width_mm=0.2)
route_pads("R2", "2", "Y1", "2", "N$2", width_mm=0.2)

# 3. Route Decoupling Loop for W5500 Bypass Capacitors (C10 to C16)
print("\n[Step 3/4] Routing local decoupling capacitor loops (power and ground)...")
bypass_routes = [
    # Cap, CapPin, IC, ICPin, Net, GroundPin
    ("C10", "1", "U2", "4", "ISO_3V3", "3"),   # C10 -> AVDD Pin 4 / AGND Pin 3
    ("C11", "1", "U2", "8", "ISO_3V3", "9"),   # C11 -> AVDD Pin 8 / AGND Pin 9
    ("C12", "1", "U2", "11", "ISO_3V3", "9"),  # C12 -> AVDD Pin 11 / AGND Pin 9
    ("C13", "1", "U2", "15", "ISO_3V3", "14"), # C13 -> AVDD Pin 15 / AGND Pin 14
    ("C14", "1", "U2", "17", "ISO_3V3", "16"), # C14 -> AVDD Pin 17 / AGND Pin 16
    ("C15", "1", "U2", "21", "ISO_3V3", "19"), # C15 -> AVDD Pin 21 / AGND Pin 19
    ("C16", "1", "U2", "28", "ISO_3V3", "29")  # C16 -> VDD Pin 28 / GND Pin 29
]

for cap, cap_pin, ic, ic_pin, net, gnd_pin in bypass_routes:
    # Route Cap Pin 1 to IC Power Pin
    route_pads(cap, cap_pin, ic, ic_pin, net, width_mm=0.3)
    # Route Cap Pin 2 to nearest IC Ground Pin (low inductance return path)
    route_pads(cap, "2", ic, gnd_pin, "ISO_GND", width_mm=0.3)

# 4. Route LDO Regulator Power Tracks
print("\n[Step 4/4] Routing linear regulator input/output paths...")
# Host LDO:
route_pads("U5", "3", "J2", "1", "VCC_5V", width_mm=0.5)      # 5V Input from Host header
route_pads("U5", "1", "J2", "2", "GND", width_mm=0.5)         # GND to Host Header GND
route_pads("C2", "1", "U5", "3", "VCC_5V", width_mm=0.5)      # Input Cap
route_pads("C3", "1", "U5", "2", "VCC_3V3", width_mm=0.5)     # Output Cap
# Isolated LDO:
route_pads("U6", "3", "U1", "6", "ISO_5V", width_mm=0.5)      # 5V Input from DCDC Out
route_pads("U6", "1", "U1", "4", "ISO_GND", width_mm=0.5)     # GND to DCDC Output GND
route_pads("C4", "1", "U6", "3", "ISO_5V", width_mm=0.5)      # Input Cap
route_pads("C5", "1", "U6", "2", "ISO_3V3", width_mm=0.5)     # Output Cap

# Save the board
pcbnew.SaveBoard(PCB_FILE, board)
print("\n✅ Programmatic point-to-point routing completed!")
print(f"✅ Board file saved with traces at: {PCB_FILE}")
print("==================================================")
