# ARCADE

Instrument control and analysis code for **ARCADE** (Automated Robotic Continuous Arrayed Droplet
Electroporator), a droplet-microfluidic platform for arrayed CRISPR screening in primary human T cells.

This repository contains the code needed to reproduce the automated workflow and the quantitative
analysis reported in the paper. It is not a general-purpose library: the instrument-control scripts
drive specific hardware and need the configuration described below.

## Contents

| Path | Language | What it does |
|---|---|---|
| `analysis/carryover_analysis.py` | Python | Quantifies inter-droplet carryover from continuous PMT time-series data. Produces Figure 2c–e. |
| `instrument-control/pulse-generator/htPulseManager.ino` | Arduino C++ | ESP32 firmware. Generates the electroporation pulse train on two digital outputs and accepts `PulseOn(duration_us, interval_us)` / `PulseOff` over serial. |
| `instrument-control/pulse-generator/pulse_generator_client.py` | Python | Serial console for the firmware above. |
| `instrument-control/pump-server/pump_server.py` | Python | Flask service exposing the CETONI neMESYS syringe pump over HTTP (`/initiate`, `/aspirate`, `/dispense`) so the liquid handler can drive it. |
| `opentrons/protocol_01_setup.py` | Python | Opentrons OT-2 protocol: single-row setup and alignment run. |
| `opentrons/protocol_02_experiment.py` | Python | Opentrons OT-2 protocol: full arrayed plug-train generation. |

Both Opentrons protocols call the pump server over HTTP at each well, which is what keeps aspiration
and robot motion synchronised.

## Hardware

- Opentrons OT-2 with a P300 single-channel GEN2 pipette
- CETONI neMESYS low-pressure syringe pump with the CETONI SDK (Windows)
- ESP32 development board driving the electroporation electrodes
- Photomultiplier tube with in-line fluorescence detection for the carryover measurement

## Configuration

Four values are specific to a given installation and must be changed before anything will run.
Each is marked `CONFIGURE` in the source.

| File | Setting | Example in this repository |
|---|---|---|
| `pulse_generator_client.py` | serial port of the ESP32 | `COM5` |
| `pump_server.py` | CETONI SDK install path and device-config folder | `C:\ProgramData\...\CETONI_SDK` |
| `protocol_01_setup.py`, `protocol_02_experiment.py` | IP address of the PC running `pump_server.py` | `169.254.211.193` |
| both Opentrons protocols | target rows and the number of wells to address | rows and loop bounds near the top of `run()` |

## Installation

```bash
git clone https://github.com/<org>/arcade-platform.git
cd arcade-platform
pip install -r requirements.txt
```

The CETONI SDK is a separate vendor installation and is not pip-installable. The ESP32 firmware is
flashed with the Arduino IDE (board: ESP32 Dev Module).

## Running the analysis

```bash
python analysis/carryover_analysis.py data/crosscon-data-raw.csv results/
```

Writes `fig2_carryover.png`, `fig2_carryover.svg`, `processed_droplets.csv` and `summary.json`.

The pipeline is the one described in the Methods: threshold and temporal peak-width filtering to
identify FITC-high plugs, phase-locked co-localisation of the blank carrier droplets, interquartile
plateau averaging over a 0.6 s window, and comparison of the first and last blanks against the local
oil baseline. Parameters are module-level constants at the top of the file.

## Running the instrument

1. On the Windows PC attached to the pump, start the server: `python instrument-control/pump-server/pump_server.py`
2. Flash `htPulseManager.ino` to the ESP32 and start the pulse train with `pulse_generator_client.py`
3. Upload the Opentrons protocol to the OT-2 and run it

## Citation

If you use this code, please cite the paper. See `CITATION.cff`.

## Licence

MIT. See `LICENSE`.
