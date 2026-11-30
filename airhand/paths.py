from pathlib import Path
import os
import sys

ROOT = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1]))
DATA = Path(os.environ.get('LOCALAPPDATA', str(Path.home()/'.local/share')))/'AirHand'


def data_dir():
    DATA.mkdir(parents=True, exist_ok=True)
    return DATA
