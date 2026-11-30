# Validation record — 2026-11-30

Release: **0.2.0-beta.1**. Target: Windows 10/11 x64, standard CPython 3.15.
Python 3.13 was the previous target and is no longer targeted by this release.

Completed on Windows 11 x64 with **CPython 3.15.0**:

- Installed all 19 pinned runtime dependencies from CPython 3.15 Windows x64
  wheels using `requirements-win-lock.txt`, `--require-hashes` and
  `--only-binary=:all:`. `pip check` found no broken requirements.
- **25 unit tests passed**: gesture transitions, click/drag timing, release,
  hysteresis, scrolling, malformed landmarks, input expiry, epoch rejection,
  preview gating, calibration gating, release retry, validated settings,
  Windows input structure sizes and negative monitor coordinates.
- Model SHA-256 verification passed. MediaPipe 1.1.1 loaded a
  HandLandmarker and completed CPU inference on a synthetic blank frame.
- `tools/ui_smoke.py`: all UI tabs, preview gate and clean shutdown passed.
- `tools/build_windows.py`: the PyInstaller 6.22.3 Windows x64 bundle built
  successfully with Python 3.15.0.
- `Setup_AirHand.bat` completed in a clean temporary folder when given the
  supplied `pythonw.exe` path; setup correctly used its sibling `python.exe`,
  created the virtual environment, verified packages and ran model inference.

Not verified:

- Actual webcam capture, camera-driver recovery and real gesture accuracy.
- Actual SendInput, global F8/F9 behavior, display scaling and long-running use.
- Launching the compiled bundle on a clean PC without Python, or installer and
  signing behavior.

These are the reasons this is a **beta**, with a Windows acceptance plan in
WINDOWS_ACCEPTANCE.md. Automated tests and successful bundle creation do not
establish end-to-end hardware reliability.
