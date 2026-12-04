"""
HTTP control server for the CETONI neMESYS syringe pump.

Exposes the pump to the Opentrons OT-2 so that aspiration and robot motion stay synchronised.
The protocols in ../../opentrons/ call these endpoints at every well:

    GET /initiate                  calibrate the pump and pull the priming volume
    GET /aspirate?duration=<s>     aspirate for <s> seconds at 1 uL/s
    GET /dispense?duration=<s>     dispense for <s> seconds at 5 uL/s

Run this on the Windows PC physically connected to the pump, then point the Opentrons protocol
at that PC's IP address.

CONFIGURE: the three CETONI SDK paths below (library path, DLL and device-configuration folder)
are specific to the SDK installation and to the pump configuration exported from CETONI Elements.

The server binds to 0.0.0.0:5000 with no authentication. Run it only on an isolated
instrument network.

Requires: flask, and the CETONI SDK (qmixsdk), which is a vendor installation and is not on PyPI.
"""

import sys
import os
import ctypes
from flask import Flask, request

# Your Cetoni SDK Paths
sys.path.append("C:\\ProgramData\\python\\internalProject\\CETONI_SDK\\lib\\python")
from qmixsdk import qmixbus
from qmixsdk import qmixpump
from qmixsdk.qmixbus import UnitPrefix, TimeUnit
from qmixsdk.qmixpump import VolumeUnit

app = Flask(__name__)

# --- 1. CETONI BUS INITIALIZATION ---
if sys.platform.startswith("win32"):
    print(os.getcwd())
    bus_api = ctypes.windll.LoadLibrary(
        "C:\\ProgramData\\python\\internalProject\\CETONI_SDK\\labbCAN_Bus_API.dll")
else:
    bus_api = ctypes.cdll.LoadLibrary(r"liblabbCAN_Bus_API.so")

bus = qmixbus.Bus()
bus.open("C:\\ProgramData\\python\\internalProject\\CETONI_SDK\\config\\Shih")
bus.start()


# --- 2. PUMP FUNCTIONS ---
def pump_initiation(level_1):
    print('Initiating...')
    pump1 = qmixpump.Pump()
    pump1.lookup_by_device_index(1)
    pump1.clear_fault()
    pump1.enable(True)
    pump1.calibrate()

    timer = qmixbus.PollingTimer(50000)
    timer.wait_until(pump1.is_calibration_finished, True)
    print(pump1.get_pump_name(), "is calibrated ...")

    pump1.set_volume_unit(UnitPrefix.micro, VolumeUnit.litres)
    pump1.set_flow_unit(UnitPrefix.micro, VolumeUnit.litres, TimeUnit.per_second)
    pump1.set_syringe_param(3.26, 59)

    pump1.pump_volume(level_1, 1)
    print("Position 1 max fill level is", pump1.get_volume_max(), "uL.")

    wait_timer = qmixbus.PollingTimer(60000)
    wait_timer.wait_until(pump1.is_pumping, False)
    print('Initiation is done, position 1 fill level is:', pump1.get_fill_level(), 'uL.')


def pump_dosing(level_1, flowrate_1):
    pump1 = qmixpump.Pump()
    pump1.lookup_by_device_index(1)
    pump1.clear_fault()
    pump1.enable(True)
    pump1.set_volume_unit(UnitPrefix.micro, VolumeUnit.litres)
    pump1.set_flow_unit(UnitPrefix.micro, VolumeUnit.litres, TimeUnit.per_second)

    # Start pump
    pump1.pump_volume(level_1, flowrate_1)

    # Calculate exactly how many milliseconds this should take, plus a 5-second safety buffer
    expected_time_ms = int((abs(level_1) / flowrate_1) * 1000) + 5000

    # Wait until finished using the dynamic timer
    timeout_timer = qmixbus.PollingTimer(expected_time_ms)
    timeout_timer.wait_until(pump1.is_pumping, False)


# --- 3. FLASK SERVER ENDPOINTS ---
@app.route('/initiate', methods=['GET'])
def initiate():
    print("\n" + "=" * 50)
    print("🚀 INITIATION SIGNAL RECEIVED FROM OPENTRONS!")
    print("⚙️  Calibrating pump and pulling initial volume...")
    print("=" * 50)

    # This runs your existing initiation function and pulls -15uL to start
    pump_initiation(-5)

    print("🟢 INITIATION COMPLETE!\n")
    return "Success", 200


@app.route('/aspirate', methods=['GET'])
def aspirate():
    duration = float(request.args.get('duration', 0))

    if duration > 0:
        flowrate = 1
        target_volume = -(flowrate * duration)

        print("\n" + "=" * 50)
        print("✅ OK SIGNAL RECEIVED FROM OPENTRONS!")
        print(f"⚙️  PUMP RUNNING: Aspirating {target_volume} uL...")
        print(f"⏳ WAITING: {duration} seconds...")
        print("=" * 50)

        pump_dosing(target_volume, flowrate)

        print("🟢 ASPIRATION COMPLETE! Sending Opentrons to the next well.\n")

    return "Success", 200


@app.route('/dispense', methods=['GET'])
def dispense():
    duration = float(request.args.get('duration', 0))

    if duration > 0:
        # Match this to your Opentrons protocol flowrate expectation
        flowrate = 5.0
        target_volume = (flowrate * duration)

        print("\n" + "=" * 50)
        print("💧 DISPENSE SIGNAL RECEIVED!")
        print(f"⚙️  PUMP RUNNING: Dispensing {target_volume} uL...")
        print(f"⏳ WAITING: {duration} seconds...")
        print("=" * 50)

        pump_dosing(target_volume, flowrate)

        print("🟢 DISPENSE COMPLETE!\n")

    return "Success", 200


# --- 4. MAIN EXECUTION ---
if __name__ == '__main__':
    print("\nServer is running! You can now start the Opentrons protocol.")
    app.run(host='0.0.0.0', port=5000)
