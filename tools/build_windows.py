"""Build on Windows after Setup_AirHand.bat. Produces a portable folder."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

if sys.platform != 'win32':
    raise SystemExit('Run this build script on Windows; cross-compilation is not supported.')
subprocess.run([sys.executable,'-m','pip','install','pyinstaller==6.22.3'],check=True)
subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onedir',
    '--windowed','--name','AirHand','--icon',str(ROOT/'assets/airhand.ico'),
    '--add-data',str(ROOT/'assets')+';assets','--add-data',str(ROOT/'models')+';models',
    '--add-data',str(ROOT/'docs')+';docs','--collect-all','mediapipe',
    '--collect-all','cv2','--recursive-copy-metadata','mediapipe',str(ROOT/'launch.py')],cwd=ROOT,check=True)
print('Build ready in dist\\AirHand. Test the entire folder on a clean Windows machine.')
