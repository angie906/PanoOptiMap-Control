# Panoramic Optical Mapping Control Software

## Overview

This software platform was developed for panoramic optical mapping experiments of Langendorff-perfused beating mouse hearts.

The system provides synchronized control of:
- 8 high-speed cameras
- DLP LightCrafter projectors
- electrical stimulation hardware
- automated experimental workflows

The platform combines a Python-based graphical user interface (GUI) with a microcontroller-based synchronization framework to achieve precise timing control between imaging, illumination, and electrical stimulation. In addition to acquisition control, the framework supports experimental automation.


## Features

- Synchronized triggering of 8 cameras
- Control of multiple DLP LightCrafter 4500 devices
- Electrical stimulation control
- GUI-based experiment configuration
- Automated acquisition sequences
- Serial-to-parallel microcontroller communication
- Multi-device synchronization using TTL triggering
- Pattern projection support for geometric calibration
- 8 cameras Real-time experiment monitoring


## System Architecture

The control framework consists of two primary layers:

1. Host Computer Layer
   - Python GUI
   - Experiment configuration
   - Device parameter management
   - Automation control

2. Embedded Control Layer
   - Propeller 2 microcontroller
   - Hardware trigger generation
   - Parallel synchronization control
   - Timing-critical operations (validated microsecond-level)

The host computer communicates with the microcontroller through a serial interface, while the microcontroller distributes synchronized TTL trigger signals to all connected devices.