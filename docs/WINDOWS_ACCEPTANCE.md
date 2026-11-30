# Windows release acceptance

Run these on the target Windows PC before calling the app production-ready.
The automated install, test, UI smoke and bundle-build checks were run on
Windows 11 x64 (see VALIDATION.md); hardware and clean-PC checks below remain.

1. Fresh Windows 10/11 x64, standard CPython **3.15.0**: extract to a path with
   spaces; run Setup_AirHand.bat; verify all dependencies and model inference.
2. Run Diagnostics.bat and `python -m unittest discover -s tests -v` using the
   `.venv\Scripts\python.exe` interpreter. Run `tools\ui_smoke.py` too.
3. First launch: Preview only prevents all cursor, click, drag and scroll
   actions. Close the app, reopen, and verify saved settings.
4. Start/stop camera repeatedly; test denied permissions, disconnected camera,
   a camera already used by another application and camera indexes 0/1.
5. Disable preview. In a harmless ordinary window, test F8 arm/pause, neutral
   opening before input, pointing, click, hold-drag, drop, right click, scrolling
   and rapid successive clicks. Check that unintentional poses do not click.
6. While dragging, hide the hand, unplug the webcam, stop camera, press F8,
   press F9, and close the app in separate trials. Confirm button release and
   that control never resumes without F8. Test F9 with another app focused.
7. Show two hands and the wrong preferred hand: control must pause. Verify
   hand labels against the mirrored preview on your webcam.
8. Test 100%, 125%, 150% and 200% display scaling; move between monitors,
   including one positioned left of the primary monitor. All corners of the
   selected display must be reachable. Verify the footer is always visible.
9. Calibrate with open and closed pinches. Open-hand calibration must fail
   gracefully; valid calibration saves and cannot arm control mid-calibration.
10. Simulate slow tracking/heavy load. Stale frames must not click or drag.
    Stop camera and F9 must remain available. Confirm recovery via F8.
11. Review app logs after a 30-minute session. Ensure they contain no images or
    landmarks, remain bounded in size, and include useful error messages.
12. Build with Build_EXE.bat; test the **entire** dist\AirHand folder on a clean
    PC with no Python installed. Test camera/model loading, F8/F9 and shutdown.
13. If distributing an installer, compile tools\AirHand.iss with Inno Setup 6.
    Test installation, optional shortcut, normal launch, uninstall and license
    inclusion. Consider digital signing for a public release.

Record OS build, camera model, monitor scaling, average FPS, inference time,
accidental-click count and outcomes. Tune thresholds from measured behavior.
