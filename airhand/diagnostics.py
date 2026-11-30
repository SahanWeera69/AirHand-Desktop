from importlib import metadata
import platform
import struct
import sys

from . import __version__
from .paths import data_dir


def report(model_test=False):
    lines = [f'AirHand {__version__}',f'Python {platform.python_version()} ({struct.calcsize("P")*8}-bit)',
             f'OS {platform.system()} {platform.release()}',f'App data: {data_dir()}']
    for package in ('mediapipe','opencv-contrib-python','numpy','Pillow'):
        try: lines.append(f'{package}: {metadata.version(package)}')
        except metadata.PackageNotFoundError: lines.append(f'{package}: MISSING')
    from .models import model_path
    try:
        path = model_path()
        lines.append('Tracking model checksum: OK')
        if model_test:
            import mediapipe as mp
            import numpy as np
            opts = mp.tasks.vision.HandLandmarkerOptions(
                base_options=mp.tasks.BaseOptions(model_asset_path=str(path)),
                running_mode=mp.tasks.vision.RunningMode.VIDEO,num_hands=2)
            with mp.tasks.vision.HandLandmarker.create_from_options(opts) as detector:
                detector.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,
                                                   data=np.zeros((480,640,3),dtype=np.uint8)),1)
            lines.append('MediaPipe CPU inference: OK (synthetic blank frame)')
    except Exception as exc: lines.append(f'Model check FAILED: {exc}')
    try:
        import tkinter
        lines.append(f'Tkinter: {tkinter.TkVersion}')
    except ImportError: lines.append('Tkinter: MISSING')
    lines.append('No camera is opened by this diagnostic. Logs never contain camera frames.')
    return '\n'.join(lines)


if __name__ == '__main__':
    result = report('--model-test' in sys.argv)
    print(result)
    if 'FAILED' in result or 'MISSING' in result:
        sys.exit(1)
