"""Run on a desktop session. No camera or mouse injection is used."""
from pathlib import Path
import sys
import tkinter as tk

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from airhand.app import App

root = tk.Tk()
app = App(root,demo=True)
root.geometry('1000x700')
root.update()
for tab in (app.live,app.settings_tab,app.guide):
    app.tabs.select(tab)
    root.update()
app.gate.toggle()
assert not app.gate.active, 'Demo must never arm desktop control'
app.close()
print('UI tabs, preview gate and close: OK')
