# AirHand

**A hands-free mouse controlled by webcam hand gestures.**

[![Windows 10/11](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D4?logo=windows)](https://www.microsoft.com/windows)
[![Python 3.15](https://img.shields.io/badge/Python-3.15-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE.txt)

AirHand tracks one hand with your webcam and turns a small set of gestures into
mouse movement, clicks, dragging and scrolling. It is a local Windows desktop
application built with Python, OpenCV and MediaPipe Tasks.

![AirHand gesture guide](AirHand%20gesture%20guide-1.png)

> **Beta software:** tested on Windows 11 with CPython 3.15.0, but not yet
> certified for production use. Read [known limitations and validation
> status](docs/VALIDATION.md) before relying on it.

## Features

- Move the pointer by pointing with your index finger.
- Left-click, right-click, drag and scroll with configurable hand gestures.
- Pause/resume with **F8** and exit with **F9**.
- Preview-only mode is enabled on first launch; mouse actions are gated until
  you explicitly enable control.
- Hand tracking runs locally using the bundled MediaPipe model.
- Includes settings, pinch calibration, diagnostics, a graphical user guide,
  desktop shortcut helper and Windows packaging scripts.

## Requirements

- Windows 10 or 11, 64-bit x64.
- Standard (GIL-enabled) **CPython 3.15 x64** with Tkinter.
- Webcam and internet access during setup to download pinned Python wheels.

This release targets Python 3.15 only. It does not target Python 3.13,
Windows ARM, free-threaded Python, secure desktop prompts, or controlling
elevated applications.

## Install and run

1. Download and extract this repository to a folder.
2. Install standard CPython 3.15 x64 from [python.org](https://www.python.org/downloads/).
   Ensure the Python Launcher (`py`) is installed, or note the path to
   `python.exe`.
3. Run **`Setup_AirHand.bat`**. It creates a project-local `.venv`, installs
   hash-verified Windows wheels and checks the tracking model.
4. Run **`Start_AirHand.bat`**. Click **Start camera** in the app; the camera
   does not start automatically.

If the Python Launcher cannot find 3.15, pass the interpreter explicitly:

```bat
Setup_AirHand.bat "C:\Path\To\Python315\python.exe"
```

The setup script also accepts `pythonw.exe` and selects its sibling
`python.exe` so setup messages remain visible. If upgrading an existing
checkout from another Python version, rename or remove its `.venv` first;
virtual environments are tied to the interpreter that created them.

## Using gestures

Start with **Preview only** enabled and check that your hand is tracked.
To send mouse input, turn Preview only off in Settings, save, restart the
camera, show one hand and press F8. Open your pinch briefly after enabling
control to confirm the neutral starting pose.

| Action | Gesture |
| --- | --- |
| Move | Extend your index finger and move your hand |
| Left click | Pinch thumb and index finger, then release |
| Drag and drop | Hold the thumb-index pinch, move, then release |
| Right click | Pinch thumb and middle finger, then release |
| Scroll | Extend index and middle fingers, then move up or down |
| Pause/resume | Press **F8** |
| Exit | Press **F9** or close the window |

Some laptops require **Fn+F8** or **Fn+F9**. Keep a physical mouse available
while trying the beta. See the [full user guide](docs/User_Guide.html) for
settings, calibration, privacy details and troubleshooting.

## Safety and privacy

- AirHand does not save or upload camera frames. Frames are processed in
  memory for hand tracking.
- Preview-only mode prevents cursor, click, drag and scroll actions. Control
  requires an explicit setting change and F8.
- Tracking loss and stale frames disarm control; the app attempts to release
  an active drag when control is interrupted.
- The MediaPipe runtime may send performance/utilization metrics to Google
  according to its upstream notice. See [third-party notices](docs/THIRD_PARTY_NOTICES.txt).
- This beta can misclassify gestures. Use the physical mouse for precision
  work or recovery, and do not use it to interact with secure prompts.

## Development and validation

Use the project environment created by setup:

```bat
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe -m airhand.diagnostics --model-test
.venv\Scripts\python.exe tools\ui_smoke.py
```

`python launch.py --demo` opens the UI without starting a camera or sending
input. The demo uses the normal AirHand settings directory.

The GitHub Actions workflow runs tests, model diagnostics, UI smoke checks and
a Windows bundle build on Python 3.15. Current local validation results and
remaining hardware acceptance checks are in [docs/VALIDATION.md](docs/VALIDATION.md)
and [docs/WINDOWS_ACCEPTANCE.md](docs/WINDOWS_ACCEPTANCE.md).

## Build a portable Windows bundle

After setup, run **`Build_EXE.bat`**. It installs the pinned PyInstaller
version and builds the portable `dist\AirHand` directory. Distribute the
entire folder, not only `AirHand.exe`. The optional Inno Setup recipe is
[`tools/AirHand.iss`](tools/AirHand.iss). Neither the executable nor installer
is prebuilt or signed in this repository; test packaged builds on a clean
Windows machine before distribution.

## Repository contents

- `airhand/` — application, gesture processing, safety gate, settings and
  Windows input.
- `assets/`, `models/` — application artwork and bundled hand-landmarker
  model.
- `tests/` — automated unit tests.
- `tools/` — UI smoke check and Windows build/shortcut recipes.
- `docs/` — user guide, validation notes and third-party license notices.
- `requirements.txt` and `requirements-win-lock.txt` — pinned dependencies
  and hash-verified Windows wheel lock.

## License

AirHand source and original assets are licensed under the [MIT License](LICENSE.txt).
The bundled MediaPipe model and Python dependencies retain their respective
upstream licenses and terms; see [third-party notices](docs/THIRD_PARTY_NOTICES.txt)
and `docs/licenses/`.
