import hashlib
from pathlib import Path
import urllib.request

from .paths import ROOT, data_dir

MODEL_URL = 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task'
MODEL_SHA256 = 'fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1'


def verify(path):
    if not Path(path).is_file() or hashlib.sha256(Path(path).read_bytes()).hexdigest() != MODEL_SHA256:
        raise ValueError('Tracking model missing or checksum mismatch')
    return Path(path)


def model_path():
    bundled = ROOT/'models/hand_landmarker.task'
    cached = data_dir()/'hand_landmarker.task'
    for path in (bundled,cached):
        try: return verify(path)
        except ValueError: pass
    raise ValueError('Tracking model unavailable or corrupt')


def ensure_model():
    try: return model_path()
    except ValueError: pass
    path = data_dir()/'hand_landmarker.task'
    temp = path.with_suffix('.download')
    try:
        with urllib.request.urlopen(MODEL_URL,timeout=45) as source, temp.open('wb') as target:
            size = 0
            while chunk := source.read(65536):
                size += len(chunk)
                if size > 32_000_000: raise ValueError('Unexpected model size')
                target.write(chunk)
        verify(temp)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return path
