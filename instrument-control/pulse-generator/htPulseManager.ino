// ARCADE electroporation pulse generator - ESP32 firmware.
//
// Drives the electroporation electrodes through two digital outputs: PIN1 carries the pulse and
// PIN2 is held HIGH between pulses to provide a path to ground.
//
// Serial commands at 115200 baud:
//     PulseOn(<duration_us>,<interval_us>)   start the pulse train
//     PulseOff                               stop it
//
// CONFIGURE: DIGITAL_OUTPUT_PIN1 / PIN2 if the electrodes are wired to different GPIOs.
// Board: ESP32 Dev Module. See pulse_generator_client.py for a serial console.

#define DIGITAL_OUTPUT_PIN1 23
#define DIGITAL_OUTPUT_PIN2 22

// Variables to manage pulsing state
unsigned long pulseDuration = 0; // Duration of each pulse in microseconds
unsigned long pulseInterval = 0; // Interval between pulses in milliseconds
unsigned long lastPulseTime = 0; // Time when the last pulse occurred
bool shouldPulse = false;        // Flag to control pulsing

void setup() {
    Serial.begin(115200); // Initialize serial communication at 115200 baud rate
    pinMode(DIGITAL_OUTPUT_PIN1, OUTPUT); // Set the digital pins as output
    pinMode(DIGITAL_OUTPUT_PIN2, OUTPUT);
    digitalWrite(DIGITAL_OUTPUT_PIN1, LOW);  // Turn off the output pin
    digitalWrite(DIGITAL_OUTPUT_PIN2, HIGH);  // Provide a route to ground
}

void loop() {
    // Check if there are any incoming serial commands
    if (Serial.available() > 0) {
        String command = Serial.readStringUntil('\n'); // Read the command from serial
        handleCommand(command); // Handle the received command
    }

    // Check if the system should pulse and if the interval time has passed
    if (shouldPulse && (micros() - lastPulseTime >= pulseInterval)) {
        pulse(); // Perform a pulse
        lastPulseTime = micros(); // Update the time of the last pulse
    }
}

void handleCommand(String command) {
    // Handling the PulseOn command
    if (command.startsWith("PulseOn")) {
        int firstComma = command.indexOf('(');
        int lastComma = command.indexOf(',');
        int endBracket = command.indexOf(')');

        // Extract pulse duration and interval from the command
        pulseDuration = command.substring(firstComma + 1, lastComma).toInt();
        pulseInterval = command.substring(lastComma + 1, endBracket).toInt();
        shouldPulse = true; // Enable pulsing
    } 
    // Handling the PulseOff command
    else if (command == "PulseOff") {
        shouldPulse = false; // Disable pulsing
    }
}

void pulse() {
    // Perform a single pulse
    digitalWrite(DIGITAL_OUTPUT_PIN1, HIGH); // Turn on the output pin
    digitalWrite(DIGITAL_OUTPUT_PIN2, LOW);  // remove path to ground
    delayMicroseconds(pulseDuration);        // Wait for the duration of the pulse
    digitalWrite(DIGITAL_OUTPUT_PIN1, LOW);  // Turn off the output pin
    digitalWrite(DIGITAL_OUTPUT_PIN2, HIGH);  // Provide a route to ground
}
