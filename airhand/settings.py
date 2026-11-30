from dataclasses import asdict, dataclass, fields
import json
import math
import os
from pathlib import Path

from .paths import data_dir


@dataclass
class Settings:
    camera: int = 0
    monitor: int = 0
    hand: str = 'Either'
    smoothing: float = 0.055
    pinch: float = 0.30
    drag_delay: float = 0.40
    scroll_speed: int = 1
    scroll_enabled: bool = True
    right_enabled: bool = True
    preview_only: bool = True
    skeleton: bool = True
    left: float = 0.15
    top: float = 0.15
    right: float = 0.85
    bottom: float = 0.85
    notice_seen: bool = False

    def validate(self):
        ranges = {'camera': (0,15), 'monitor': (0,31), 'smoothing': (.01,.2),
                  'pinch': (.12,.48), 'drag_delay': (.25,1.0), 'scroll_speed': (1,5),
                  'left': (0,.45), 'top': (0,.45), 'right': (.55,1), 'bottom': (.55,1)}
        for name, (lo,hi) in ranges.items():
            value = getattr(self,name)
            expected = type(getattr(Settings(),name))
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
                raise ValueError(f'Invalid setting: {name}')
            if expected is int and not isinstance(value,int):
                raise ValueError(f'{name} must be a whole number')
            if not lo <= value <= hi:
                raise ValueError(f'{name} must be between {lo} and {hi}')
        if self.hand not in ('Either','Left','Right'):
            raise ValueError('Choose Either, Left or Right hand')
        for name in ('scroll_enabled','right_enabled','preview_only','skeleton','notice_seen'):
            if not isinstance(getattr(self,name),bool):
                raise ValueError(f'{name} must be true or false')
        return self

    def save(self, path=None):
        self.validate()
        path = Path(path) if path else data_dir()/'settings.json'
        path.parent.mkdir(parents=True,exist_ok=True)
        temp = path.with_suffix('.tmp')
        with temp.open('w',encoding='utf-8') as stream:
            json.dump(asdict(self),stream,indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        temp.replace(path)

    @classmethod
    def load(cls, path=None):
        path = Path(path) if path else data_dir()/'settings.json'
        if not path.exists():
            return cls(), ''
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
            if not isinstance(data,dict):
                raise ValueError('Settings must be an object')
            known = {f.name for f in fields(cls)}
            return cls(**{k:v for k,v in data.items() if k in known}).validate(), ''
        except (OSError,ValueError,TypeError) as exc:
            return cls(), f'Saved settings could not be loaded; defaults are in use. {exc}'
