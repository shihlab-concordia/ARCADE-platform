"""
Serial console for the ARCADE electroporation pulse generator.

Sends commands to the ESP32 running htPulseManager.ino in the same directory:
    PulseOn(<duration_us>,<interval_us>)   start the pulse train
    PulseOff                               stop it
    exit                                   close the connection

CONFIGURE: set `serial_port` to the port the ESP32 enumerates on
(Windows "COM5", macOS "/dev/tty.usbserial-*", Linux "/dev/ttyUSB0").

Requires: pyserial
"""

import serial
import time

# Replace with your ESP32's serial port name
serial_port = 'COM5'
baud_rate = 115200

# Try to establish a serial connection
try:
    ser = serial.Serial(serial_port, baud_rate, timeout=1)
    print(f"Connected to {serial_port} at {baud_rate} baud.")
except Exception as e:
    print(f"Failed to connect to {serial_port}: {e}")
    exit(1)

# Function to send a command to the ESP32
def send_command(command):
    ser.write((command + '\n').encode())
    time.sleep(0.1)
    while ser.in_waiting:
        response = ser.readline().decode().strip()
        print("ESP32:", response)

# Main loop
try:
    while True:
        command = input("Enter command (or type 'exit' to quit): ")
        if command.lower() == 'exit':
            break
        send_command(command)

except KeyboardInterrupt:
    print("\nProgram terminated")

finally:
    ser.close()
    print("Serial connection closed.")
