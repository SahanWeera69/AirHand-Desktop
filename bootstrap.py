"""Source installer. Uses this interpreter and never modifies global packages."""
import json
from pathlib import Path
import platform
import struct
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parent


def run(*args):
    subprocess.run([str(a) for a in args],cwd=ROOT,check=True)


def main():
    if sys.platform != 'win32' or platform.machine().upper() not in ('AMD64','X86_64'):
        raise RuntimeError('This release requires Windows 10/11 x64.')
    if sys.version_info[:2] != (3,15) or struct.calcsize('P') != 8:
        raise RuntimeError('Use CPython 3.15 x64.')
    if hasattr(sys,'_is_gil_enabled') and not sys._is_gil_enabled():
        raise RuntimeError('Use the standard Python 3.15 build, not the free-threaded build.')
    target = ROOT/'.venv'
    python = target/'Scripts/python.exe'
    if python.exists():
        info = json.loads(subprocess.check_output([str(python),'-c',
            'import json,sys,struct; print(json.dumps([list(sys.version_info[:2]),struct.calcsize("P")]))'],text=True))
        if info != [[3,15],8]:
            raise RuntimeError('This folder has a virtual environment for a different Python version. Rename or remove .venv, or extract this release into a fresh folder, then run setup again.')
    else:
        print('Creating an isolated Python 3.15 environment...')
        venv.EnvBuilder(with_pip=True).create(target)
    run(python,'-m','pip','install','--only-binary=:all:','--require-hashes','-r',ROOT/'requirements-win-lock.txt')
    run(python,'-m','pip','check')
    run(python,'-c','from airhand.models import ensure_model; print("Model ready:",ensure_model())')
    run(python,'-m','airhand.diagnostics','--model-test')
    print('\nSetup complete. Open Start_AirHand.bat. First launch defaults to Preview only.')


if __name__ == '__main__':
    try: main()
    except Exception as exc:
        print(f'\nSetup did not complete: {exc}',file=sys.stderr)
        sys.exit(1)
