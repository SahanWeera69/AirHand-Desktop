"""Input boundary: epochs, frame expiry, independent watchdog, and release."""
import math
import threading
import time


class Gate:
    def __init__(self,backend,clock=time.monotonic):
        self.backend, self.clock = backend,clock
        self.lock = threading.RLock()
        self.active = False
        self.preview = True
        self.inhibited = False
        self.epoch = 0
        self.held = False
        self.frame_at = -math.inf
        self.ui_at = self.clock()
        self.reason = 'Start the camera in preview mode'

    def pause(self,reason='Paused'):
        with self.lock:
            self.active = False
            self.epoch += 1
            self.reason = reason
            if self.held:
                self.backend.up()
                self.held = False

    def frame(self,captured_at,has_hand):
        with self.lock:
            self.frame_at = captured_at if has_hand else -math.inf
            if self.active and not has_hand:
                self.pause('Hand lost — show hand, then press F8')

    def toggle(self):
        with self.lock:
            if self.active:
                self.pause()
            elif self.preview:
                self.reason = 'Preview only — turn off Preview only in Settings'
            elif self.inhibited:
                self.reason = 'Calibration is running — wait until it finishes'
            elif self.clock()-self.frame_at > .30:
                self.reason = 'Show one hand to the camera before enabling'
            else:
                self.active = True
                self.epoch += 1
                self.reason = 'Active — F8 pauses, F9 quits'

    def check(self):
        with self.lock:
            if self.active and (self.clock()-self.frame_at > .35 or self.clock()-self.ui_at > .8):
                self.pause('Tracking or interface stalled — press F8 to resume')
            # Retry release if the OS rejected an earlier release event.
            if not self.active and self.held:
                self.backend.up()
                self.held = False

    def apply(self,actions,epoch,captured_at):
        with self.lock:
            if not self.active or self.preview or epoch != self.epoch or self.clock()-captured_at > .30:
                return
            try:
                for action in actions:
                    op,*values = action
                    if op == 'move':
                        self.backend.move(*values)
                    elif op == 'down' and not self.held:
                        self.backend.down()
                        self.held = True
                    elif op == 'up' and self.held:
                        self.backend.up()
                        self.held = False
                    elif op == 'click':
                        self.backend.click(values[0])
                    elif op == 'scroll':
                        self.backend.scroll(values[0])
            except Exception:
                self.pause('Windows rejected input — control paused')
                raise
