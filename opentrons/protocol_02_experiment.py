"""
Opentrons OT-2 protocol 2 of 2: arrayed plug-train generation for ARCADE.

Visits each well of the 384-well source plate in turn and triggers an aspiration on the
CETONI pump over HTTP, building the segmented plug train that is then electroporated on chip.

CONFIGURE before running:
  WINDOWS_PC_IP   IP address of the PC running pump_server.py
  target_wells    which 384-well rows to address
  range(...)      number of wells to visit; must not exceed len(target_wells)

Note: on a 384-well plate each row holds 24 wells, so rows ['A','B'] give 48 target wells
while the loop below visits 32. Set both to the number of conditions in your array.

Upload to the OT-2 with the Opentrons app. pump_server.py must already be running.
"""

from opentrons import protocol_api
import urllib.request
import urllib.error

metadata = {
    'protocolName': '(Experiment) Opentrons Cetoni Workflow Alternating',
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
    # target_wells = [well for row in ['G', 'H', 'I', 'J', 'K', 'L', 'M', 'N'] for well in plate_384.rows_by_name()[row]]
    target_wells = [well for row in ['A', 'B'] for well in plate_384.rows_by_name()[row]]

    def trigger_pump_initiation():
        """Signals the Windows PC to INITIATE and CALIBRATE the pump."""
        if not protocol.is_simulating():
            try:
                # Long timeout (60s) because physical calibration takes time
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
    arm.move_to(plate_96['A9'].bottom(z=1))
    trigger_pump_initiation()

    # Steps 3 & 4: Aspirate 3 uL from 96-well plate A1
    arm.move_to(plate_96['A9'].bottom(z=1))
    trigger_pump_aspiration(3)
    arm.move_to(plate_96['A9'].top(z=5))

    # Step 5: 32 transit and aspirate in the same 384 well plate
    # 32 total wells (16x2) 
    for i in range(32):

        arm.move_to(target_wells[i].bottom())

        # Even indices (0, 2, 4...) -> A1, A3, B1...
        if i % 2 == 0:
            trigger_pump_aspiration(1)  # 1s
        # Odd indices (1, 3, 5...) -> A2, A4, B2...
        else:
            trigger_pump_aspiration(1)  # 1s
        # 2. PULL UP STRAIGHT SLOWLY
        # Pull up to exactly 1mm above the current well (z=1)
        arm.move_to(target_wells[i].top(z=1), speed=200, force_direct=True)

        # 3. ZIP HORIZONTALLY TO THE NEXT WELL
        # Move across the plate while maintaining the 5mm clearance
        if i < 31:  # As long as we aren't on the very last well
            arm.move_to(target_wells[i+1].top(z=1), force_direct=True)

    # Step 6: Go to 96-well plate A2 for 20s (20 uL)
    arm.move_to(plate_96['A10'].bottom(z=1))
    trigger_pump_aspiration(15)
    arm.move_to(plate_96['A10'].top(z=5))

    # Step 7: Go to 96-well plate A1 for 4s (2 uL)
    arm.move_to(plate_96['A9'].bottom(z=1))
    trigger_pump_aspiration(2)
    arm.move_to(plate_96['A9'].top(z=5))

    # Finish
    arm.return_tip()
