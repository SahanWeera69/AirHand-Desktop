import ctypes as c
from dataclasses import dataclass
import sys

U32 = c.c_uint32
I32 = c.c_int32
PTR = c.c_size_t


class MOUSEINPUT(c.Structure):
    _fields_ = [('dx',I32),('dy',I32),('mouseData',U32),('dwFlags',U32),('time',U32),('dwExtraInfo',PTR)]


class KEYBDINPUT(c.Structure):
    _fields_ = [('wVk',c.c_uint16),('wScan',c.c_uint16),('dwFlags',U32),('time',U32),('dwExtraInfo',PTR)]


class HARDWAREINPUT(c.Structure):
    _fields_ = [('uMsg',U32),('wParamL',c.c_uint16),('wParamH',c.c_uint16)]


class UNION(c.Union):
    _fields_ = [('mi',MOUSEINPUT),('ki',KEYBDINPUT),('hi',HARDWAREINPUT)]


class INPUT(c.Structure):
    _anonymous_ = ('u',)
    _fields_ = [('type',U32),('u',UNION)]


@dataclass
class Monitor:
    name: str
    left: int
    top: int
    right: int
    bottom: int


def dpi_awareness():
    if sys.platform == 'win32':
        try:
            c.windll.user32.SetProcessDpiAwarenessContext(c.c_void_p(-4))
        except (AttributeError,OSError):
            c.windll.user32.SetProcessDPIAware()


class Windows:
    def __init__(self):
        if sys.platform != 'win32':
            raise RuntimeError('Mouse control requires Windows 10/11 x64')
        self.api = c.WinDLL('user32',use_last_error=True)
        self.api.SendInput.argtypes = (U32,c.POINTER(INPUT),c.c_int)
        self.api.SendInput.restype = U32
        self.api.SetCursorPos.argtypes = (c.c_int,c.c_int)
        self.api.SetCursorPos.restype = c.c_int
        self.api.GetAsyncKeyState.argtypes = (c.c_int,)
        self.api.GetAsyncKeyState.restype = c.c_short
        self.monitors = self._monitors()
        self.monitor = self.monitors[0]

    def _monitors(self):
        class RECT(c.Structure):
            _fields_ = [('left',I32),('top',I32),('right',I32),('bottom',I32)]
        found = []
        callback_type = c.WINFUNCTYPE(c.c_int,c.c_void_p,c.c_void_p,c.POINTER(RECT),c.c_ssize_t)
        def callback(_monitor,_dc,rect,_data):
            r = rect.contents
            found.append(Monitor(f'Display {len(found)+1}  ·  {r.right-r.left} × {r.bottom-r.top}',
                                 r.left,r.top,r.right,r.bottom))
            return 1
        cb = callback_type(callback)
        self.api.EnumDisplayMonitors.argtypes = (c.c_void_p,c.c_void_p,callback_type,c.c_ssize_t)
        self.api.EnumDisplayMonitors.restype = c.c_int
        if not self.api.EnumDisplayMonitors(None,None,cb,0) or not found:
            raise c.WinError(c.get_last_error())
        return found

    def select(self,index):
        self.monitor = self.monitors[min(index,len(self.monitors)-1)]

    def key(self,vk):
        return bool(self.api.GetAsyncKeyState(vk) & 0x8000)

    def _send(self,flags,data=0):
        event = INPUT(type=0,mi=MOUSEINPUT(0,0,data & 0xffffffff,flags,0,0))
        if self.api.SendInput(1,c.byref(event),c.sizeof(INPUT)) != 1:
            raise OSError('SendInput rejected by Windows. Elevated windows may block input.')

    def move(self,x,y):
        m = self.monitor
        x,y = min(1,max(0,x)),min(1,max(0,y))
        if not self.api.SetCursorPos(round(m.left+x*(m.right-m.left-1)),round(m.top+y*(m.bottom-m.top-1))):
            raise OSError('Windows could not move the pointer')

    def down(self): self._send(0x0002)
    def up(self): self._send(0x0004)
    def click(self,button):
        down,up = (0x0002,0x0004) if button == 'left' else (0x0008,0x0010)
        try:
            self._send(down)
        finally:
            self._send(up)
    def scroll(self,steps): self._send(0x0800,int(steps)*120)


class Demo:
    """Non-Windows UI preview only. No real input, ever."""
    monitors = [Monitor('Demo display · 1920 × 1080',0,0,1920,1080)]
    def select(self,index): pass
    def key(self,vk): return False
    def move(self,*a): pass
    def down(self): pass
    def up(self): pass
    def click(self,*a): pass
    def scroll(self,*a): pass
