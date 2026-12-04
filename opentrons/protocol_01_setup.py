"""
Opentrons OT-2 protocol 1 of 2: setup and alignment run for ARCADE.

Addresses a single row of the 384-well plate so that plate alignment, tip height and
pump synchronisation can be checked before the full run. Each well visit triggers an
aspiration on the CETONI pump over HTTP.

CONFIGURE before running:
  WINDOWS_PC_IP   IP address of the PC running pump_server.py
  target_wells    which 384-well rows to address
  range(...)      number of wells to visit; must not exceed len(target_wells)

Upload to the OT-2 with the Opentrons app. pump_server.py must already be running.
"""

from opentrons import protocol_api
import urllib.request
import urllib.error

metadata = {
    'protocolName': '(Setup) Opentrons Cetoni Workflow Alternating',
    'author': 'ZY',
    'apiLevel': '2.14'
}

# --- IMPORTANT: IP of your Windows PC running cetoni_server.py ---
WINDOWS_PC_IP = "169.254.211.193"
INITIATE_URL = f"http://{WINDOWS_PC_IP}:5000/initiate"
ASPIRATE_URL = f"http://{WINDOWS_PC_IP}:5000/aspirate"


def run(protocol: protocol_api.ProtocolContext):

    # Turn on light
    protocol.set_rail_lights(False)

    # 1. Load Labware
    plate_96 = protocol.load_labware('corning_96_wellplate_360ul_flat', '6')
    plate_384 = protocol.load_labware('biorad_384_wellplate_50ul', '3')
    tiprack = protocol.load_labware('opentrons_96_tiprack_300ul', '9')

    # Load Instrument
    arm = protocol.load_instrument('p300_single_gen2', 'left', tip_racks=[tiprack])
    arm.default_speed = 200

    # Build a single sequential list for Rows A through H (8 rows * 24 wells = 192 wells)
    #target_wells = [well for row in ['A', 'B', 'C', 'D'] for well in plate_384.rows_by_name()[row]]
    target_wells = [well for row in ['I'] for well in plate_384.rows_by_name()[row]] #******check

    def trigger_pump_initiation():
        """Signals the Windows PC to INITIATE and CALIBRATE the pump."""
        if not protocol.is_simulating():
            try:
                # Long timeout (120s) because physical calibration takes time
                response = urllib.request.urlopen(INITIATE_URL, timeout=120)
                response.read()
            except Exception as e:
                protocol.comment(f"WARNING: Pump initiation failed: {e}")
                protocol.delay(seconds=60)
        else:
            protocol.delay(seconds=60)

    def trigger_pump_aspiration(duration_seconds):
        """Signals the Windows PC to ASPIRATE."""
        if not protocol.is_simulating():
            try:
                url = f"{ASPIRATE_URL}?duration={duration_seconds}"
                response = urllib.request.urlopen(url, timeout=duration_seconds + 5)
                response.read()
            except Exception as e:
                protocol.comment(f"WARNING: Pump connection failed: {e}")
                protocol.delay(seconds=duration_seconds)
        else:
            protocol.delay(seconds=duration_seconds)

    # --- WORKFLOW EXECUTION ---

    # Step 2: Pick up tip
    arm.pick_up_tip()

    # --- NEW STEP: Initiate Pump at 96-well plate A1 ---
    # We hover safely at z=5 so the calibration movements don't crash into the well floor.
    arm.move_to(plate_96['F1'].bottom(z=1)) #******check
    trigger_pump_initiation()

    # Steps 3 & 4: Aspirate 5 uL from 96-well plate A1
    arm.move_to(plate_96['F1'].bottom(z=1)) #******check
    trigger_pump_aspiration(3)
    arm.move_to(plate_96['F1'].top(z=5)) #******check

    # Step 5: 192 transit and aspirate in the same 384 well plate
    # 192 total wells (96x2)
    for i in range(24): #******check

        arm.move_to(target_wells[i].bottom())

        # Even indices (0, 2, 4...) -> A1, A3, B1...
        if i % 2 == 0:
            trigger_pump_aspiration(1)  # 3s
        # Odd indices (1, 3, 5...) -> A2, A4, B2...
        else:
            trigger_pump_aspiration(1)  # 2s
        # 2. PULL UP STRAIGHT SLOWLY
        # Pull up to exactly 5mm above the current well (z=5)
        arm.move_to(target_wells[i].top(z=1), speed=200, force_direct=True)

        # 3. ZIP HORIZONTALLY TO THE NEXT WELL
        # Move across the plate while maintaining the 5mm clearance
        if i < 23:  # As long as we aren't on the very last well #******check
            arm.move_to(target_wells[i+1].top(z=1), force_direct=True)

    # Step 6: Go to 96-well plate A2 for 10s (5 uL)
    arm.move_to(plate_96['F2'].bottom(z=1)) #******check
    trigger_pump_aspiration(1)
    arm.move_to(plate_96['F2'].top(z=5)) #******check

    # Step 7: Go to 96-well plate A1 for 4s (2 uL)
    arm.move_to(plate_96['F1'].bottom(z=1)) #******check
    trigger_pump_aspiration(2)
    arm.move_to(plate_96['F1'].top(z=5)) #******check

    # Finish
    arm.return_tip()