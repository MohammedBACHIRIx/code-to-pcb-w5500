import os
from circuit_synth import circuit, Component, Net

os.environ["KICAD_SYMBOL_DIR"] = r"C:\Program Files\KiCad\10.0\share\kicad\symbols"

@circuit(name="W5500_Board")
def my_circuit():
    # Power Nets - Host Side (Non-Isolated)
    vcc_5v = Net('VCC_5V')
    vcc_3v3 = Net('VCC_3V3')
    gnd = Net('GND')

    # Power Nets - Isolated Side (Network Side)
    iso_5v = Net('ISO_5V')
    iso_3v3 = Net('ISO_3V3')
    iso_gnd = Net('ISO_GND')

    # SPI Nets - Host Side
    spi_sclk_host = Net('SPI_SCLK_HOST')
    spi_mosi_host = Net('SPI_MOSI_HOST')
    spi_miso_host = Net('SPI_MISO_HOST')
    spi_cs_host = Net('SPI_CS_HOST')
    w5500_rst_host = Net('W5500_RST_HOST')
    w5500_int_host = Net('W5500_INT_HOST')

    # SPI Nets - Isolated Side
    spi_sclk_iso = Net('SPI_SCLK_ISO')
    spi_mosi_iso = Net('SPI_MOSI_ISO')
    spi_miso_iso = Net('SPI_MISO_ISO')
    spi_cs_iso = Net('SPI_CS_ISO')
    w5500_rst_iso = Net('W5500_RST_ISO')
    w5500_int_iso = Net('W5500_INT_ISO')

    # Ethernet Differential Nets
    txp = Net('TXP')
    txn = Net('TXN')
    rxp = Net('RXP')
    rxn = Net('RXN')

    # --- 1. Connectors ---
    # Host Connector: 2x5 pin header
    host_conn = Component(
        symbol="Connector_Generic:Conn_02x05_Odd_Even",
        ref="J2",
        value="Host_Interface",
        footprint="Connector_PinHeader_2.54mm:PinHeader_2x05_P2.54mm_Vertical"
    )
    host_conn['1'] += vcc_5v
    host_conn['2'] += gnd
    host_conn['3'] += spi_sclk_host
    host_conn['4'] += spi_cs_host
    host_conn['5'] += spi_mosi_host
    host_conn['6'] += spi_miso_host
    host_conn['7'] += w5500_rst_host
    host_conn['8'] += w5500_int_host
    host_conn['10'] += gnd

    # RJ45 MagJack with integrated magnetics & LEDs
    rj45 = Component(
        symbol="Connector:RJ45_Hanrun_HR911105A_Horizontal",
        ref="J1",
        value="Hanrun_HR911105A",
        footprint="Connector_RJ:RJ45_Hanrun_HR911105A_Horizontal"
    )
    rj45['1'] += txp          # TD+
    rj45['2'] += txn          # TD-
    rj45['3'] += rxp          # RD+
    rj45['4'] += iso_3v3      # TCT (Transmit Center Tap)
    rj45['5'] += iso_3v3      # RCT (Receive Center Tap)
    rj45['6'] += rxn          # RD-
    rj45['8'] += iso_gnd      # Termination Common
    rj45['SH'] += iso_gnd     # Shield Ground

    # --- 2. Power & Isolation ---
    # Mornsun B0505S-1WR3 (5V to 5V isolated DC-DC) represented by TMA-0505S
    dcdc = Component(
        symbol="Converter_DCDC:TMA-0505S",
        ref="U1",
        value="Mornsun_B0505S-1WR3",
        footprint="Converter_DCDC:Converter_DCDC_TRACO_TMA-05xxS_12xxS_Single_THT"
    )
    dcdc['1'] += vcc_5v       # +Vin
    dcdc['2'] += gnd          # -Vin
    dcdc['4'] += iso_gnd      # -Vout
    dcdc['6'] += iso_5v       # +Vout

    # Host LDO: AMS1117-3.3 (Host 5V to 3.3V)
    ldo_host = Component(
        symbol="Regulator_Linear:AMS1117-3.3",
        ref="U5",
        value="TLV1117LV33_Host",
        footprint="Package_TO_SOT_SMD:SOT-223-3_TabPin2"
    )
    ldo_host['3'] += vcc_5v   # VI
    ldo_host['2'] += vcc_3v3  # VO
    ldo_host['1'] += gnd      # GND

    # Isolated LDO: AMS1117-3.3 (Isolated 5V to 3.3V)
    ldo_iso = Component(
        symbol="Regulator_Linear:AMS1117-3.3",
        ref="U6",
        value="TLV1117LV33_Isolated",
        footprint="Package_TO_SOT_SMD:SOT-223-3_TabPin2"
    )
    ldo_iso['3'] += iso_5v    # VI
    ldo_iso['2'] += iso_3v3   # VO
    ldo_iso['1'] += iso_gnd   # GND

    # Digital Isolator 1: Si8641BD-B-IS (SPI Signals: SCLK, MOSI, CS, MISO)
    iso1 = Component(
        symbol="Isolator:Si8641BD-B-IS",
        ref="U3",
        value="Si8641",
        footprint="Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm"
    )
    # Side A (Host)
    iso1['1'] += vcc_3v3          # VDD1
    iso1['2'] += gnd              # GND1
    iso1['8'] += gnd              # GND1
    iso1['7'] += vcc_3v3          # EN1
    iso1['3'] += spi_sclk_host    # A1 (In)
    iso1['4'] += spi_mosi_host    # A2 (In)
    iso1['5'] += spi_cs_host      # A3 (In)
    iso1['6'] += spi_miso_host    # A4 (Out)
    # Side B (Isolated)
    iso1['16'] += iso_3v3         # VDD2
    iso1['15'] += iso_gnd         # GND2
    iso1['9'] += iso_gnd          # GND2
    iso1['10'] += iso_3v3         # EN2
    iso1['14'] += spi_sclk_iso    # B1 (Out)
    iso1['13'] += spi_mosi_iso    # B2 (Out)
    iso1['12'] += spi_cs_iso      # B3 (Out)
    iso1['11'] += spi_miso_iso    # B4 (In)

    # Digital Isolator 2: Si8642BD-B-IS (Reset and Interrupt)
    iso2 = Component(
        symbol="Isolator:Si8642BD-B-IS",
        ref="U4",
        value="Si8642",
        footprint="Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm"
    )
    # Side A (Host)
    iso2['1'] += vcc_3v3          # VDD1
    iso2['2'] += gnd              # GND1
    iso2['8'] += gnd              # GND1
    iso2['7'] += vcc_3v3          # EN1
    iso2['3'] += w5500_rst_host   # A1 (In)
    iso2['4'] += gnd              # A2 (In, tie unused input to GND)
    iso2['5'] += w5500_int_host   # A3 (Out)
    iso2['6'] += Net('SPARE_HOST_OUT') # A4 (Out, unused)
    # Side B (Isolated)
    iso2['16'] += iso_3v3         # VDD2
    iso2['15'] += iso_gnd         # GND2
    iso2['9'] += iso_gnd          # GND2
    iso2['10'] += iso_3v3         # EN2
    iso2['14'] += w5500_rst_iso   # B1 (Out)
    iso2['13'] += Net('SPARE_ISO_OUT') # B2 (Out, unused)
    iso2['12'] += w5500_int_iso   # B3 (In)
    iso2['11'] += iso_gnd         # B4 (In, tie unused input to GND)

    # --- 3. W5500 Ethernet Controller ---
    w5500 = Component(
        symbol="Interface_Ethernet:W5500",
        ref="U2",
        value="W5500",
        footprint="Package_QFP:LQFP-48_7x7mm_P0.5mm"
    )
    # Power and Ground
    for pin in ['4', '8', '11', '15', '17', '21']:
        w5500[pin] += iso_3v3     # AVDD
    w5500['28'] += iso_3v3        # VDD (Digital VDD)
    for pin in ['3', '9', '14', '16', '19', '48']:
        w5500[pin] += iso_gnd     # AGND
    w5500['29'] += iso_gnd        # GND (Digital GND)
    
    # SPI & Control
    w5500['33'] += spi_sclk_iso   # SCLK
    w5500['35'] += spi_mosi_iso   # MOSI
    w5500['34'] += spi_miso_iso   # MISO
    w5500['32'] += spi_cs_iso     # SCSn
    w5500['37'] += w5500_rst_iso  # RSTn
    w5500['36'] += w5500_int_iso  # INTn
    
    # Ethernet PHY Interface
    w5500['2'] += txp             # TXP
    w5500['1'] += txn             # TXN
    w5500['6'] += rxp             # RXP
    w5500['5'] += rxn             # RXN
    
    # Mode Configuration (Auto-negotiation)
    w5500['45'] += iso_gnd        # PMODE0
    w5500['44'] += iso_gnd        # PMODE1
    w5500['43'] += iso_gnd        # PMODE2

    # Crystal Oscillator
    xtal = Component(
        symbol="Device:Crystal",
        ref="Y1",
        value="25MHz",
        footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm"
    )
    w5500['30'] += xtal['1']      # XI/CLKIN
    w5500['31'] += xtal['2']      # XO

    # --- 4. Resistors & Passive Filters ---
    # Bias resistor for differential PHY (12.4k 1%)
    r_bias = Component(
        symbol="Device:R",
        ref="R1",
        value="12.4k 1%",
        footprint="Resistor_SMD:R_0603_1608Metric"
    )
    r_bias['1'] += w5500['10']    # EXRES1
    r_bias['2'] += iso_gnd

    # Crystal bias feedback (1M)
    r_xtal = Component(
        symbol="Device:R",
        ref="R2",
        value="1M",
        footprint="Resistor_SMD:R_0603_1608Metric"
    )
    r_xtal['1'] += xtal['1']
    r_xtal['2'] += xtal['2']

    # Isolated SPI Control Pull-ups
    r_rst_pull = Component(symbol="Device:R", ref="R3", value="10k", footprint="Resistor_SMD:R_0603_1608Metric")
    r_rst_pull['1'] += w5500_rst_iso
    r_rst_pull['2'] += iso_3v3

    r_int_pull = Component(symbol="Device:R", ref="R4", value="10k", footprint="Resistor_SMD:R_0603_1608Metric")
    r_int_pull['1'] += w5500_int_iso
    r_int_pull['2'] += iso_3v3

    r_cs_pull = Component(symbol="Device:R", ref="R5", value="10k", footprint="Resistor_SMD:R_0603_1608Metric")
    r_cs_pull['1'] += spi_cs_iso
    r_cs_pull['2'] += iso_3v3

    # RJ45 Green LED (Link)
    r_led1 = Component(symbol="Device:R", ref="R6", value="330R", footprint="Resistor_SMD:R_0603_1608Metric")
    r_led1['1'] += iso_3v3
    rj45['9'] += r_led1['2']       # LED1 Anode
    rj45['10'] += w5500['25']      # LED1 Cathode (LINKLED)

    # RJ45 Yellow LED (Activity)
    r_led2 = Component(symbol="Device:R", ref="R7", value="330R", footprint="Resistor_SMD:R_0603_1608Metric")
    r_led2['1'] += iso_3v3
    rj45['11'] += r_led2['2']      # LED2 Anode
    rj45['12'] += w5500['27']      # LED2 Cathode (ACTLED)

    # --- 5. Decoupling & Filtering Capacitors ---
    # LDO Bypass Caps
    c_ldo_h_in = Component(symbol="Device:C", ref="C2", value="10uF", footprint="Capacitor_SMD:C_0805_2012Metric")
    c_ldo_h_in['1'] += vcc_5v
    c_ldo_h_in['2'] += gnd

    c_ldo_h_out = Component(symbol="Device:C", ref="C3", value="10uF", footprint="Capacitor_SMD:C_0805_2012Metric")
    c_ldo_h_out['1'] += vcc_3v3
    c_ldo_h_out['2'] += gnd

    c_ldo_i_in = Component(symbol="Device:C", ref="C4", value="10uF", footprint="Capacitor_SMD:C_0805_2012Metric")
    c_ldo_i_in['1'] += iso_5v
    c_ldo_i_in['2'] += iso_gnd

    c_ldo_i_out = Component(symbol="Device:C", ref="C5", value="10uF", footprint="Capacitor_SMD:C_0805_2012Metric")
    c_ldo_i_out['1'] += iso_3v3
    c_ldo_i_out['2'] += iso_gnd

    # Isolator Bypass Caps
    c_iso1_v1 = Component(symbol="Device:C", ref="C6", value="0.1uF", footprint="Capacitor_SMD:C_0603_1608Metric")
    c_iso1_v1['1'] += vcc_3v3
    c_iso1_v1['2'] += gnd

    c_iso1_v2 = Component(symbol="Device:C", ref="C7", value="0.1uF", footprint="Capacitor_SMD:C_0603_1608Metric")
    c_iso1_v2['1'] += iso_3v3
    c_iso1_v2['2'] += iso_gnd

    c_iso2_v1 = Component(symbol="Device:C", ref="C8", value="0.1uF", footprint="Capacitor_SMD:C_0603_1608Metric")
    c_iso2_v1['1'] += vcc_3v3
    c_iso2_v1['2'] += gnd

    c_iso2_v2 = Component(symbol="Device:C", ref="C9", value="0.1uF", footprint="Capacitor_SMD:C_0603_1608Metric")
    c_iso2_v2['1'] += iso_3v3
    c_iso2_v2['2'] += iso_gnd

    # W5500 Power Decoupling Caps (AVDD & VDD)
    for i, pin in enumerate(['4', '8', '11', '15', '17', '21', '28']):
        cap = Component(symbol="Device:C", ref=f"C{10+i}", value="0.1uF", footprint="Capacitor_SMD:C_0603_1608Metric")
        cap['1'] += iso_3v3
        cap['2'] += iso_gnd

    c_w55_bulk = Component(symbol="Device:C", ref="C17", value="10uF", footprint="Capacitor_SMD:C_0805_2012Metric")
    c_w55_bulk['1'] += iso_3v3
    c_w55_bulk['2'] += iso_gnd

    # W5500 PLL / Regulator Filter Caps
    c_1v2 = Component(symbol="Device:C", ref="C18", value="0.1uF", footprint="Capacitor_SMD:C_0603_1608Metric")
    c_1v2['1'] += w5500['22']    # 1V2O
    c_1v2['2'] += iso_gnd

    c_vbg = Component(symbol="Device:C", ref="C19", value="10nF", footprint="Capacitor_SMD:C_0603_1608Metric")
    c_vbg['1'] += w5500['18']    # VBG
    c_vbg['2'] += iso_gnd

    c_tocap = Component(symbol="Device:C", ref="C20", value="1uF", footprint="Capacitor_SMD:C_0603_1608Metric")
    c_tocap['1'] += w5500['20']  # TOCAP
    c_tocap['2'] += iso_gnd

    # Crystal Load Caps
    c_xtal1 = Component(symbol="Device:C", ref="C21", value="18pF", footprint="Capacitor_SMD:C_0603_1608Metric")
    c_xtal1['1'] += xtal['1']
    c_xtal1['2'] += iso_gnd

    c_xtal2 = Component(symbol="Device:C", ref="C22", value="18pF", footprint="Capacitor_SMD:C_0603_1608Metric")
    c_xtal2['1'] += xtal['2']
    c_xtal2['2'] += iso_gnd

    # MagJack Center Tap Filters
    c_tct = Component(symbol="Device:C", ref="C23", value="0.1uF", footprint="Capacitor_SMD:C_0603_1608Metric")
    c_tct['1'] += rj45['4']       # TCT
    c_tct['2'] += iso_gnd

    c_rct = Component(symbol="Device:C", ref="C24", value="0.1uF", footprint="Capacitor_SMD:C_0603_1608Metric")
    c_rct['1'] += rj45['5']       # RCT
    c_rct['2'] += iso_gnd

if __name__ == "__main__":
    os.makedirs("circuits", exist_ok=True)
    c = my_circuit()
    c.generate_kicad_project(project_name="W5500_Board", force_regenerate=True)
    print("Project generated successfully!")
