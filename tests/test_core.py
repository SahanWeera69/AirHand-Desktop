from dataclasses import replace
import ctypes
import json
import math
from pathlib import Path
import tempfile
import unittest

from airhand.gestures import Engine, Sample, sample
from airhand.safety import Gate
from airhand.settings import Settings
from airhand.models import verify
from airhand.wininput import INPUT, MOUSEINPUT, Monitor, Windows


OPEN = Sample(.5,.5,1.,1.,False,.5)


class GestureTests(unittest.TestCase):
    def setUp(self):
        self.engine = Engine(Settings())

    def ready(self):
        self.engine.update(OPEN,0)
        self.engine.update(OPEN,.26)
        return self.engine.update(OPEN,.30)

    def test_arming_with_closed_pinch_never_clicks(self):
        p = replace(OPEN,left=.1)
        for t in (0,.2,.5,1,2):
            actions,_ = self.engine.update(p,t)
            self.assertEqual(actions,[])
        self.assertFalse(self.engine.ready)

    def test_click_on_release_exactly_once(self):
        self.ready()
        self.engine.update(replace(OPEN,left=.1),.4)
        self.engine.update(replace(OPEN,left=.1),.55)
        self.engine.update(OPEN,.60)
        actions,_ = self.engine.update(OPEN,.68)
        self.assertEqual(actions,[('click','left')])
        self.assertNotIn(('click','left'),self.engine.update(OPEN,.8)[0])

    def test_short_noise_is_ignored(self):
        self.ready()
        self.engine.update(replace(OPEN,left=.1),.4)
        self.engine.update(OPEN,.43)
        actions,_ = self.engine.update(OPEN,.51)
        self.assertEqual(actions,[])

    def test_drag_down_once_and_release_without_extra_click(self):
        self.ready()
        p = replace(OPEN,left=.1)
        self.engine.update(p,.4)
        a,_ = self.engine.update(p,.81)
        self.assertIn(('down',),a)
        self.assertNotIn(('down',),self.engine.update(p,.9)[0])
        self.engine.update(OPEN,1.)
        self.assertEqual(self.engine.update(OPEN,1.07)[0],[('up',)])

    def test_right_click_and_disabled_right(self):
        self.ready()
        p = replace(OPEN,right=.1)
        self.engine.update(p,.4)
        self.engine.update(OPEN,.55)
        self.assertEqual(self.engine.update(OPEN,.63)[0],[('click','right')])
        self.engine = Engine(Settings(right_enabled=False))
        self.ready()
        self.assertTrue(all(a[0] == 'move' for a in self.engine.update(p,.4)[0]))

    def test_threshold_hysteresis_does_not_release_early(self):
        self.ready()
        self.engine.update(replace(OPEN,left=.1),.4)
        for t in (.5,.6,.7):
            actions,_ = self.engine.update(replace(OPEN,left=.38),t)
            self.assertEqual(actions,[])
        self.assertEqual(self.engine.pinch_kind,'left')

    def test_screen_clamping(self):
        self.ready()
        actions,_ = self.engine.update(replace(OPEN,x=9,y=-2),.5)
        _,x,y = actions[0]
        self.assertTrue(0<=x<=1 and 0<=y<=1)

    def test_scroll_after_pinch_and_debounce(self):
        self.ready()
        p = replace(OPEN,scroll=True)
        self.assertEqual(self.engine.update(p,.4)[0],[])
        self.engine.update(replace(p,scroll_y=.4),.6)
        self.engine.update(replace(OPEN,left=.1),.7)
        self.engine.update(OPEN,.85)
        self.engine.update(OPEN,.93)
        self.assertEqual(self.engine.update(p,1.)[0],[])
        actions,_ = self.engine.update(replace(p,scroll_y=.35),1.2)
        self.assertTrue(any(a[0]=='scroll' for a in actions))

    def test_reset_requires_neutral_again(self):
        self.ready()
        self.engine.reset()
        self.assertFalse(self.engine.ready)
        self.assertIsNone(self.engine.xy)

    def test_invalid_landmarks(self):
        with self.assertRaises(ValueError): sample([],640,480)
        p = [(math.nan,0,0)]*21
        with self.assertRaises(ValueError): sample(p,640,480)
        with self.assertRaises(ValueError): sample([(0,0,0)]*21,640,480)


class Sink:
    def __init__(self): self.actions = []
    def down(self): self.actions.append(('down',))
    def up(self): self.actions.append(('up',))
    def move(self,*a): self.actions.append(('move',*a))
    def click(self,*a): self.actions.append(('click',*a))
    def scroll(self,*a): self.actions.append(('scroll',*a))


class GateTests(unittest.TestCase):
    def setUp(self):
        self.now = 1.
        self.sink = Sink()
        self.gate = Gate(self.sink,lambda:self.now)

    def arm(self):
        self.gate.preview = False
        self.gate.frame(self.now,True)
        self.gate.toggle()
        return self.gate.epoch

    def test_preview_cannot_arm_or_send(self):
        self.gate.frame(1,True)
        self.gate.toggle()
        self.gate.apply([('down',)],self.gate.epoch,1)
        self.assertFalse(self.gate.active)
        self.assertEqual(self.sink.actions,[])

    def test_no_hand_cannot_arm(self):
        self.gate.preview = False
        self.gate.toggle()
        self.assertFalse(self.gate.active)

    def test_old_epoch_cannot_inject_after_pause_resume(self):
        old = self.arm()
        self.gate.pause()
        self.gate.toggle()
        self.gate.apply([('down',)],old,1)
        self.assertEqual(self.sink.actions,[])

    def test_stale_frame_discarded(self):
        epoch = self.arm()
        self.now += .31
        self.gate.apply([('click','left')],epoch,1)
        self.assertEqual(self.sink.actions,[])

    def test_tracking_loss_releases_once_and_disarms(self):
        epoch = self.arm()
        self.gate.apply([('down',),('down',)],epoch,1)
        self.gate.frame(1,False)
        self.gate.pause()
        self.assertEqual(self.sink.actions,[('down',),('up',)])
        self.assertFalse(self.gate.active)

    def test_watchdog_and_ui_stall(self):
        epoch = self.arm()
        self.gate.apply([('down',)],epoch,1)
        self.now = 1.36
        self.gate.check()
        self.assertFalse(self.gate.active)
        self.assertEqual(self.sink.actions[-1],('up',))
        self.gate.frame(1.36,True)
        self.gate.toggle()
        self.gate.ui_at = 0
        self.gate.check()
        self.assertFalse(self.gate.active)

    def test_calibration_blocks_arm(self):
        self.gate.preview = False
        self.gate.frame(1,True)
        self.gate.inhibited = True
        self.gate.toggle()
        self.assertFalse(self.gate.active)

    def test_release_retry_after_os_error(self):
        epoch = self.arm()
        self.gate.apply([('down',)],epoch,1)
        real = self.sink.up
        self.sink.up = lambda: (_ for _ in ()).throw(OSError('OS rejected release'))
        with self.assertRaises(OSError): self.gate.pause()
        self.assertFalse(self.gate.active)
        self.assertTrue(self.gate.held)
        self.sink.up = real
        self.gate.check()
        self.assertFalse(self.gate.held)


class SettingsTests(unittest.TestCase):
    def test_roundtrip_in_path_with_spaces(self):
        with tempfile.TemporaryDirectory(prefix='AirHand test ') as folder:
            p = Path(folder)/'settings.json'
            s = Settings(camera=2,preview_only=False)
            s.save(p)
            loaded,warning = Settings.load(p)
            self.assertEqual(loaded,s)
            self.assertFalse(warning)

    def test_bad_types_and_nan_rejected(self):
        for name,value in [('pinch',math.nan),('camera',True),('camera',1.4),('preview_only','false'),('hand','Other'),('left',.9)]:
            with self.subTest(name=name):
                with self.assertRaises(ValueError): replace(Settings(),**{name:value}).validate()

    def test_corrupt_json_falls_back_without_deletion(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/'settings.json'
            p.write_text('broken')
            settings,warning = Settings.load(p)
            self.assertEqual(settings,Settings())
            self.assertTrue(warning)
            self.assertEqual(p.read_text(),'broken')

    def test_unknown_fields_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/'settings.json'
            p.write_text(json.dumps({'camera':3,'future_setting':1}))
            settings,warning = Settings.load(p)
            self.assertEqual(settings.camera,3)
            self.assertFalse(warning)


class NativeTests(unittest.TestCase):
    def test_windows_structure_size_on_x64(self):
        if ctypes.sizeof(ctypes.c_void_p)==8:
            self.assertEqual(ctypes.sizeof(INPUT),40)
            self.assertEqual(ctypes.sizeof(MOUSEINPUT),32)

    def test_monitor_mapping_including_negative_coordinates(self):
        class API:
            def SetCursorPos(self,x,y): self.xy=(x,y); return 1
        w = Windows.__new__(Windows)
        w.api = API()
        w.monitor = Monitor('Left monitor',-1920,0,0,1080)
        w.move(0,1)
        self.assertEqual(w.api.xy,(-1920,1079))
        w.move(1,0)
        self.assertEqual(w.api.xy,(-1,0))

    def test_corrupt_model_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/'fake.task'; p.write_bytes(b'not a model')
            with self.assertRaises(ValueError): verify(p)


if __name__ == '__main__': unittest.main()
