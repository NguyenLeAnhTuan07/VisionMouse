# VisionMouse

## Overview
VisionMouse is a high-performance, multi-threaded computer vision application designed to control the operating system entirely through hand gestures. Built on top of Google's MediaPipe framework, this system is heavily optimized for zero-latency execution, minimal CPU footprint, and high-precision pointer tracking.

Unlike traditional gesture-control scripts, this project implements industrial-standard HCI (Human-Computer Interaction) algorithms, including Exponential Moving Average (EMA) filtering, physical deadzones, and dwell-time activation delays to prevent jitter and eliminate false positives.

## Core Features

- **Multi-threaded Vision Pipeline:** The camera I/O operations are isolated in a separate background thread. This allows the main gesture-processing loop to achieve maximum frame rates without hardware blocking.
- **Zero-Latency Actuation:** Bypasses high-level wrapper libraries by utilizing `pynput` to interface directly with low-level OS mouse drivers, ensuring instantaneous response times.
- **Anti-Jitter Algorithms:** Implements an EMA (Exponential Moving Average) filter combined with a dynamic squared-distance deadzone to completely eliminate biological hand tremors.
- **Dwell-Time Filtering:** Utilizes activation delays (1.0s to 1.5s) to differentiate between intentional commands and accidental hand movements across the camera field of view.
- **CPU Eco-Mode:** Incorporates frame-sync sleeping (`time.sleep`) and a lightweight tracking model (`model_complexity=0`), reducing CPU consumption significantly while maintaining a stable 60 FPS processing rate.
- **Graceful Exit:** Safely releases OS hardware hooks and terminates daemon threads upon user interruption (`KeyboardInterrupt`).

## Prerequisites

- Python 3.8 or higher.
- A functional webcam (capable of 60 FPS recommended).
- Adequate lighting for optimal MediaPipe landmark detection.

## Installation

1. Clone the repository:

```bash
git clone https://github.com/yourusername/VisionMouse.git
cd VisionMouse
```

2. Install the required dependencies via pip:

```bash
pip install opencv-python mediapipe pyautogui pynput
```

## Usage

Execute the main script from your terminal:

```bash
python main.py
```

> **Note:** For maximum performance, the `SHOW_WINDOW` variable in the script is set to `False` by default (Headless Mode). If you wish to see the tracking visualization and FPS metrics, change `SHOW_WINDOW = True` in the source code.

To terminate the application safely in headless mode, simply press `Ctrl + C` in the terminal.

## Gesture Mapping

The system utilizes a dual-hand logic architecture. The **right hand** acts as the **"Mode Selector / Navigator"**, while the **left hand** acts as the **"Action Executor"**.

### Single Hand Operations (Right or Left)

| Action | Gesture Required | Condition |
|---|---|---|
| Alt + Tab | Index, Middle, Ring extended | N/A |
| Scroll Down | Thumb, Index, Middle extended | N/A |
| Scroll Up | Index, Middle, Pinky extended | N/A |
| Volume Up | Thumb, Index extended | Hold for 3 seconds |
| Volume Down | Index, Pinky extended | Hold for 3 seconds |
| Browser Back | Index, Middle, Ring, Pinky extended | Hold for 3 seconds |

### Dual Hand Operations

The right hand determines the current operational mode.

---

#### Mode 1: Mouse Control

**Trigger:** Right Hand extends ONLY Index Finger (Navigate) or Thumb + Index + Middle (Ready for Action).

| Action | Left Hand Gesture | Right Hand State Requirement |
|---|---|---|
| Move Cursor | N/A | Index extended |
| Left Click | Thumb + Index extended | Thumb + Index + Middle extended |
| Right Click | Index + Pinky extended | Thumb + Index + Middle extended |
| Double Click | Index + Middle + Ring extended | Thumb + Index + Middle extended |
| Drag & Drop | Index + Middle extended | Thumb + Index + Middle extended |

---

#### Mode 2: System Shortcuts (Ctrl)

**Trigger:** Right Hand extends Index + Middle + Ring.

| Action | Left Hand Gesture |
|---|---|
| Copy (Ctrl + C) | Index + Middle extended |
| Paste (Ctrl + V) | Thumb + Index extended |
| Undo (Ctrl + Z) | Index + Middle + Ring extended |
| Select All (Ctrl + A) | Index + Middle + Ring + Pinky extended |

---

#### Mode 3: Media & Navigation

**Trigger:** Right Hand extends 4 fingers (Index, Middle, Ring, Pinky).

| Action | Left Hand Gesture |
|---|---|
| Play / Pause (Space) | Index + Middle + Ring + Pinky extended |
| Next / Forward (Right Arrow) | Thumb + Index extended |
| Previous / Back (Left Arrow) | Index + Middle extended |

## Architecture Notes

The mathematical calculations for distance estimation avoid computationally expensive functions like `math.hypot` (Square Root). Instead, the system relies on **Squared Distance** comparisons, significantly reducing the algorithmic overhead during real-time inference.

## License

This project is licensed under the MIT License. See the `LICENSE` file for details.
