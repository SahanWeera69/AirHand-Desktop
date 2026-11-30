"""Entry point for source launch and PyInstaller."""
from airhand.__main__ import main

if __name__ == '__main__':
    try:
        main()
    except Exception:
        import traceback
        from airhand.paths import data_dir
        path = data_dir()/'startup-error.log'
        path.write_text(traceback.format_exc(),encoding='utf-8')
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk(); root.withdraw()
            messagebox.showerror('AirHand could not start',
                f'Run Diagnostics.bat for details. Startup error saved to:\n{path}\n\n'+traceback.format_exc().splitlines()[-1])
            root.destroy()
        except Exception:
            pass
        raise
