"""Tk desktop shell. All Tk work remains on its main thread."""
from dataclasses import asdict
import logging
from logging.handlers import RotatingFileHandler
import multiprocessing as mp
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox
import webbrowser

from PIL import Image, ImageDraw, ImageTk

from . import __version__
from .gestures import Engine, sample
from .paths import ROOT, data_dir
from .safety import Gate
from .settings import Settings
from .wininput import Demo, Windows, dpi_awareness
from .worker import track

BG, PANEL, INK, MUTED, ACCENT = '#101821','#17232f','#e9f2f7','#9badbf','#79efc2'
EDGES = [(0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),(5,9),(9,10),
         (10,11),(11,12),(9,13),(13,14),(14,15),(15,16),(13,17),(0,17),(17,18),(18,19),(19,20)]


class App:
    def __init__(self,root,demo=False):
        self.root, self.demo = root,demo
        self.s,warning = Settings.load()
        if demo: self.s.preview_only = True
        self.backend = Demo() if demo else Windows()
        self.backend.select(self.s.monitor)
        self.gate = Gate(self.backend)
        self.gate.preview = self.s.preview_only
        self.engine = Engine(self.s)
        self.epoch = -1
        self.process = self.output = self.stop_event = None
        self.closed = threading.Event()
        self.calibration = None
        self.last_frame = 0
        self.last_ui_frame = 0
        self.fps = 0
        self.log = logging.getLogger('airhand')
        self.log.setLevel(logging.INFO)
        handler = RotatingFileHandler(data_dir()/'airhand.log',maxBytes=250_000,backupCount=2,encoding='utf-8')
        handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
        self.log.addHandler(handler)
        self._build()
        self._hotkey_thread = threading.Thread(target=self._watch,daemon=True)
        self._hotkey_thread.start()
        self.root.protocol('WM_DELETE_WINDOW',self.close)
        self.root.after(25,self.tick)
        if warning: self.root.after(100,lambda: messagebox.showwarning('Settings reset',warning,parent=root))

    def _build(self):
        r = self.root
        r.title('AirHand Desktop')
        r.geometry('1100x760')
        r.minsize(960,700)
        r.configure(bg=BG)
        self.logo = tk.PhotoImage(file=str(ROOT/'assets/airhand.png'))
        r.iconphoto(True,self.logo)
        style = ttk.Style(r)
        style.theme_use('clam')
        style.configure('.',font=('Segoe UI',10),background=BG,foreground=INK)
        style.configure('TFrame',background=BG)
        style.configure('TLabel',background=BG,foreground=INK)
        style.configure('Muted.TLabel',foreground=MUTED)
        style.configure('TButton',padding=(15,10),background=PANEL,foreground=INK,borderwidth=0)
        style.map('TButton',background=[('active','#2b4254')],foreground=[('disabled','#667888')])
        style.configure('Accent.TButton',background=ACCENT,foreground='#10231d',font=('Segoe UI',10,'bold'))
        style.map('Accent.TButton',background=[('active','#a9f8d9')])
        style.configure('TNotebook',background=BG,borderwidth=0)
        style.configure('TNotebook.Tab',padding=(22,12),background=PANEL,foreground=MUTED)
        style.map('TNotebook.Tab',background=[('selected',BG)],foreground=[('selected',ACCENT)])
        style.configure('TCheckbutton',background=BG,foreground=INK)
        style.map('TCheckbutton',background=[('active',BG)])
        style.configure('TCombobox',fieldbackground=PANEL,background=PANEL,foreground=INK,arrowcolor=ACCENT)
        style.map('TCombobox',fieldbackground=[('readonly',PANEL)],foreground=[('readonly',INK)])
        style.configure('TEntry',fieldbackground=PANEL,foreground=INK)
        header = ttk.Frame(r,padding=(30,22,30,18)); header.pack(fill='x')
        small = self.logo.subsample(4,4)
        self.header_icon = small
        ttk.Label(header,image=small).pack(side='left',padx=(0,16))
        title = ttk.Frame(header); title.pack(side='left')
        ttk.Label(title,text='AirHand',font=('Segoe UI',25,'bold')).pack(anchor='w')
        ttk.Label(title,text='Your hand. A little closer to magic.',style='Muted.TLabel').pack(anchor='w')
        ttk.Label(header,text=__version__+'   /   WINDOWS',style='Muted.TLabel').pack(side='right')
        footer = ttk.Frame(r,padding=(30,12)); footer.pack(side='bottom',fill='x')
        ttk.Label(footer,text='F8  enable / pause       F9  emergency exit',foreground=ACCENT).pack(side='left')
        ttk.Label(footer,text='Camera frames stay on this device',style='Muted.TLabel').pack(side='right')
        self.tabs = ttk.Notebook(r); self.tabs.pack(fill='both',expand=True,padx=28)
        self.live = ttk.Frame(self.tabs,padding=(0,18))
        self.settings_tab = ttk.Frame(self.tabs,padding=(18,18))
        self.guide = ttk.Frame(self.tabs,padding=(22,24))
        for frame,text in [(self.live,'Live view'),(self.settings_tab,'Settings'),(self.guide,'Quick guide')]:
            self.tabs.add(frame,text=text)
        self._live()
        self._settings()
        self._guide()

    def _live(self):
        self.live.columnconfigure(0,weight=1)
        self.live.columnconfigure(1,weight=0)
        self.live.rowconfigure(0,weight=1)
        left = ttk.Frame(self.live); left.grid(row=0,column=0,sticky='nsew',padx=(0,22))
        self.canvas = tk.Canvas(left,bg='#0a1119',highlightthickness=1,highlightbackground='#2a3c4d')
        self.canvas.pack(fill='both',expand=True)
        self.canvas.bind('<Configure>',lambda _e:self._placeholder() if not self.process else None)
        self.status = tk.StringVar(value='Ready when you are')
        self.detail = tk.StringVar(value='Start in preview mode. Learn the gestures, then enable control.')
        ttk.Label(left,textvariable=self.status,font=('Segoe UI',15,'bold'),foreground=ACCENT).pack(anchor='w',pady=(16,5))
        ttk.Label(left,textvariable=self.detail,wraplength=610,style='Muted.TLabel').pack(anchor='w')
        right = ttk.Frame(self.live,width=250); right.grid(row=0,column=1,sticky='ns')
        ttk.Label(right,text='SESSION',font=('Segoe UI',9,'bold'),foreground=MUTED).pack(anchor='w',pady=(0,14))
        self.start_button = ttk.Button(right,text='Start camera',command=self.start,style='Accent.TButton')
        self.start_button.pack(fill='x')
        self.toggle_button = ttk.Button(right,text='Enable control  ·  F8',command=self.gate.toggle)
        self.toggle_button.pack(fill='x',pady=8)
        ttk.Button(right,text='Stop camera',command=self.stop_camera).pack(fill='x')
        ttk.Separator(right).pack(fill='x',pady=20)
        self.mode_text = tk.StringVar(value='PREVIEW ONLY' if self.s.preview_only else 'CONTROL PAUSED')
        ttk.Label(right,textvariable=self.mode_text,foreground=ACCENT,font=('Segoe UI',11,'bold')).pack(anchor='w')
        self.metrics = tk.StringVar(value='Camera off  /  no hand')
        ttk.Label(right,textvariable=self.metrics,style='Muted.TLabel',wraplength=240).pack(anchor='w',pady=10)
        ttk.Button(right,text='Calibrate pinch',command=self.calibrate).pack(fill='x',pady=(8,4))
        ttk.Label(right,text='Relax your hand, then hold a comfortable thumb–index pinch for 2 seconds.',wraplength=235,style='Muted.TLabel').pack(anchor='w')
        ttk.Label(right,text='Pinch to click. Hold to drag.\nRaise two fingers to scroll.\nSee Quick guide for every gesture.',
                  style='Muted.TLabel',wraplength=245).pack(anchor='w',pady=(20,0))

    def _settings(self):
        f = self.settings_tab
        self.vars = {}
        def combo(row,label,name,values):
            ttk.Label(f,text=label).grid(row=row,column=0,sticky='w',padx=(0,22),pady=5)
            v = tk.StringVar(value=str(getattr(self.s,name)))
            self.vars[name] = v
            ttk.Combobox(f,textvariable=v,values=values,state='readonly',width=40).grid(row=row,column=1,sticky='w')
        combo(0,'Camera index','camera',list(range(0,8)))
        self.monitor_names = [m.name for m in self.backend.monitors]
        combo(1,'Target display','monitor',self.monitor_names)
        self.vars['monitor'].set(self.monitor_names[min(self.s.monitor,len(self.monitor_names)-1)])
        combo(2,'Control hand','hand',['Either','Left','Right'])
        for row,label,name in [(3,'Smoothing, seconds (0.01–0.20)','smoothing'),(4,'Pinch threshold (0.12–0.48)','pinch'),
                               (5,'Hold before dragging, seconds (0.25–1.0)','drag_delay')]:
            ttk.Label(f,text=label).grid(row=row,column=0,sticky='w',pady=5)
            self.vars[name] = tk.StringVar(value=str(getattr(self.s,name)))
            ttk.Entry(f,textvariable=self.vars[name],width=12).grid(row=row,column=1,sticky='w')
        combo(6,'Scroll speed','scroll_speed',list(range(1,6)))
        options = [('Preview only (no mouse input)','preview_only'),('Show hand skeleton','skeleton'),
                   ('Enable scrolling','scroll_enabled'),('Enable right click','right_enabled')]
        for row,(label,name) in enumerate(options,7):
            self.vars[name] = tk.BooleanVar(value=getattr(self.s,name))
            ttk.Checkbutton(f,text=label,variable=self.vars[name]).grid(row=row,column=0,columnspan=2,sticky='w',pady=3)
        ttk.Label(f,text='Control area inset, % (smaller area = less arm movement)',style='Muted.TLabel').grid(row=11,column=0,sticky='w',pady=(12,5))
        self.inset = tk.StringVar(value=str(round(self.s.left*100)))
        ttk.Entry(f,textvariable=self.inset,width=12).grid(row=11,column=1,sticky='w')
        bar = ttk.Frame(f); bar.grid(row=12,column=0,columnspan=2,sticky='w',pady=18)
        ttk.Button(bar,text='Save settings',command=self.save_settings,style='Accent.TButton').pack(side='left')
        ttk.Button(bar,text='Restore defaults',command=self.defaults).pack(side='left',padx=12)
        ttk.Label(f,text='Saving settings stops the camera and pauses input. Restart the camera to apply them.',style='Muted.TLabel').grid(row=13,column=0,columnspan=2,sticky='w')

    def _guide(self):
        ttk.Label(self.guide,text='A small ritual before the magic.',font=('Segoe UI',21,'bold')).pack(anchor='w',pady=(0,18))
        text = ('01   Start camera. Keep one hand in the outlined area.\n\n'
                '02   Try Preview only first. No mouse events are sent in this mode.\n\n'
                '03   Open Settings, turn off Preview only, save, then restart the camera.\n\n'
                '04   Press F8 and open your pinch for a moment. Point to move.\n\n'
                '05   Pinch thumb + index and release to click. Hold the pinch to drag.\n\n'
                '06   F8 pauses. F9 exits. Losing the hand pauses control and releases dragging.')
        ttk.Label(self.guide,text=text,wraplength=930,font=('Segoe UI',11)).pack(anchor='w')
        ttk.Separator(self.guide).pack(fill='x',pady=20)
        ttk.Label(self.guide,text='Privacy',font=('Segoe UI',12,'bold')).pack(anchor='w')
        ttk.Label(self.guide,text='AirHand does not record or upload camera frames. MediaPipe processes frames on-device. Google states that MediaPipe Tasks may send performance and usage metrics. AirHand has no analytics of its own.',wraplength=920,style='Muted.TLabel').pack(anchor='w',pady=8)
        bar = ttk.Frame(self.guide); bar.pack(anchor='w',pady=12)
        ttk.Button(bar,text='Open full manual',command=lambda:webbrowser.open((ROOT/'docs/User_Guide.html').as_uri())).pack(side='left')
        ttk.Button(bar,text='Open app data folder',command=self.open_data).pack(side='left',padx=12)

    def _placeholder(self):
        self.canvas.delete('all')
        w,h = self.canvas.winfo_width(),self.canvas.winfo_height()
        self.canvas.create_text(w/2,h/2-24,text='A I R H A N D',fill=ACCENT,font=('Segoe UI',25,'bold'))
        self.canvas.create_text(w/2,h/2+18,text='Start your camera to bring the legend to life.',fill=MUTED,font=('Segoe UI',11))

    def start(self):
        if self.process or self.demo:
            if self.demo: self.detail.set('UI demo — camera and desktop control are disabled.')
            return
        if not self.s.notice_seen:
            if not messagebox.askokcancel('Before using the camera',
                'Camera frames stay on your PC and are not recorded by AirHand. Google states that MediaPipe Tasks may send performance and usage metrics.\n\nContinue with camera tracking? See Quick guide and the manual for details.',parent=self.root):
                return
            self.s.notice_seen = True
            self.s.save()
        from .models import model_path, verify
        try:
            path = model_path()
            verify(path)
        except Exception as exc:
            messagebox.showerror('Tracking model unavailable',str(exc)+'\nRun Setup_AirHand.bat to repair.',parent=self.root)
            return
        self.gate.pause('Starting camera…')
        self.gate.frame_at = float('-inf')
        self.output = mp.get_context('spawn').Queue(maxsize=2)
        self.stop_event = mp.get_context('spawn').Event()
        self.process = mp.get_context('spawn').Process(target=track,args=(self.output,self.stop_event,self.s.camera,str(path)),daemon=True)
        self.process.start()
        self.start_button.configure(state='disabled')
        self.last_frame = time.monotonic()
        self.log.info('Camera session started; preview_only=%s',self.s.preview_only)

    def stop_camera(self):
        try: self.gate.pause('Camera stopped')
        except Exception: self.log.exception('Could not release mouse')
        self.gate.frame_at = float('-inf')
        self.calibration = None
        self.gate.inhibited = False
        if self.process:
            self.stop_event.set()
            self.process.join(.4)
            if self.process.is_alive():
                self.process.terminate()
                self.process.join(.4)
            if self.process.is_alive():
                self.process.kill()
                self.process.join(1)
            self.process.close()
            self.process = None
            self.output.cancel_join_thread()
            self.output.close()
            self.output = None
        self.engine.reset()
        self.start_button.configure(state='normal')
        self.metrics.set('Camera off  /  no hand')
        self._placeholder()

    def _watch(self):
        previous = False
        while not self.closed.wait(.015):
            try:
                if self.backend.key(0x78):
                    self.gate.pause('Emergency exit')
                    self.closed.set()
                    return
                pressed = self.backend.key(0x77)
                if pressed and not previous: self.gate.toggle()
                previous = pressed
                self.gate.check()
            except Exception:
                self.log.exception('Input watchdog error')

    def tick(self):
        if self.closed.is_set():
            self.close()
            return
        try:
            with self.gate.lock: self.gate.ui_at = time.monotonic()
            if self.process:
                packet = None
                # Drain at most a bounded queue; never monopolize the UI loop.
                for _ in range(3):
                    try: packet = self.output.get_nowait()
                    except queue.Empty: break
                if packet:
                    if packet['kind'] == 'error':
                        message = packet['message']
                        self.stop_camera()
                        self.detail.set(message)
                        messagebox.showerror('Camera unavailable',message,parent=self.root)
                    else: self.render(packet)
                if self.process and (time.monotonic()-self.last_frame > 20 or not self.process.is_alive()):
                    self.stop_camera()
                    self.detail.set('Camera process stopped or did not respond. Check diagnostics, then restart.')
            with self.gate.lock:
                active,reason = self.gate.active,self.gate.reason
            self.mode_text.set('ACTIVE' if active else 'PREVIEW ONLY' if self.s.preview_only else 'CONTROL PAUSED')
            self.toggle_button.configure(text='Pause control  ·  F8' if active else 'Enable control  ·  F8')
            self.status.set(reason)
        except Exception as exc:
            self.log.exception('Interface processing error')
            try: self.gate.pause('Control paused after error')
            except Exception: pass
            self.detail.set(str(exc))
        self.root.after(25,self.tick)

    def render(self,packet):
        now = time.monotonic()
        self.last_frame = now
        rgb = packet['rgb']
        h,w = rgb.shape[:2]
        hands = packet['hands']
        # Pause on multiple visible hands rather than switch people unexpectedly.
        points = None
        if len(hands) == 1 and (self.s.hand == 'Either' or hands[0][0] == self.s.hand):
            points = hands[0][1]
        p = None
        if points:
            try: p = sample(points,w,h)
            except ValueError as exc: self.detail.set(str(exc))
        fresh = now-packet['at'] <= .30
        self.gate.frame(packet['at'],p is not None and fresh)
        if self.gate.epoch != self.epoch:
            self.engine.reset()
            self.epoch = self.gate.epoch
        gesture = 'Show one hand' if p is None else 'Hand detected'
        if self.calibration:
            if p and fresh: self.calibration[1].append(p.left)
            if now >= self.calibration[0]: self.finish_calibration()
            else: gesture = 'Hold a comfortable thumb–index pinch…'
        elif p and fresh:
            actions,gesture = self.engine.update(p,now)
            self.gate.apply(actions,self.epoch,packet['at'])
        if not fresh: gesture = 'Frame too old — tracking paused'
        if len(hands) > 1: gesture = 'Two hands detected — use one hand to control'
        self.detail.set(gesture)
        dt = now-self.last_ui_frame if self.last_ui_frame else .033
        self.last_ui_frame = now
        self.fps = .8*self.fps+.2/max(.001,dt)
        self.metrics.set(f'{self.fps:.0f} FPS  /  {packet["ms"]:.0f} ms inference\n{len(hands)} hand(s) in view')
        image = Image.fromarray(rgb)
        draw = ImageDraw.Draw(image)
        rect = (round(w*self.s.left),round(h*self.s.top),round(w*self.s.right),round(h*self.s.bottom))
        draw.rectangle(rect,outline='#79efc2',width=2)
        if self.s.skeleton and points:
            pts = [(round(x*w),round(y*h)) for x,y,_z in points]
            for a,b in EDGES: draw.line((pts[a],pts[b]),fill='#79efc2',width=2)
            for x,y in pts: draw.ellipse((x-3,y-3,x+3,y+3),fill='#ffffff')
        size = (max(1,self.canvas.winfo_width()),max(1,self.canvas.winfo_height()))
        image.thumbnail(size,Image.Resampling.LANCZOS)
        self.preview_image = ImageTk.PhotoImage(image)
        self.canvas.delete('all')
        self.canvas.create_image(size[0]/2,size[1]/2,image=self.preview_image)

    def calibrate(self):
        if not self.process:
            messagebox.showinfo('Start camera first','Start the camera, then calibrate your pinch.',parent=self.root)
            return
        self.gate.pause('Calibrating pinch…')
        self.gate.inhibited = True
        self.calibration = [time.monotonic()+2.5,[]]

    def finish_calibration(self):
        import statistics
        values = self.calibration[1]
        self.calibration = None
        self.gate.inhibited = False
        if len(values) < 15 or statistics.median(values) > .40:
            self.gate.reason = 'Calibration incomplete — try again with a closed pinch'
            return
        threshold = round(min(.48,max(.12,statistics.median(values)+.12)),3)
        self.s.pinch = threshold
        self.s.save()
        self.vars['pinch'].set(str(threshold))
        self.engine = Engine(self.s)
        self.gate.reason = f'Pinch calibrated to {threshold:.3f} — F8 enables control'

    def save_settings(self):
        try:
            data = asdict(self.s)
            for name,v in self.vars.items():
                if name == 'monitor': data[name] = self.monitor_names.index(v.get())
                elif name in ('camera','scroll_speed'): data[name] = int(v.get())
                elif name in ('smoothing','pinch','drag_delay'): data[name] = float(v.get())
                else: data[name] = v.get()
            inset = float(self.inset.get())/100
            data.update(left=inset,top=inset,right=1-inset,bottom=1-inset)
            settings = Settings(**data).validate()
            if self.demo: settings.preview_only = True
            self.stop_camera()
            settings.save()
            self.s = settings
            self.gate.preview = settings.preview_only
            self.backend.select(settings.monitor)
            self.engine = Engine(settings)
            self.gate.reason = 'Settings saved — restart the camera'
            self.tabs.select(self.live)
        except (ValueError,OSError) as exc:
            messagebox.showerror('Settings not saved',str(exc),parent=self.root)

    def defaults(self):
        defaults = Settings()
        for name,v in self.vars.items():
            v.set(self.monitor_names[0] if name == 'monitor' else getattr(defaults,name))
        self.inset.set('15')

    def open_data(self):
        import os
        if hasattr(os,'startfile'): os.startfile(str(data_dir()))

    def close(self):
        self.closed.set()
        try: self.stop_camera()
        finally: self.root.destroy()


def run(demo=False):
    dpi_awareness()
    root = tk.Tk()
    App(root,demo)
    root.mainloop()
