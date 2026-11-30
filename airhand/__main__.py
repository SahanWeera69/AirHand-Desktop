import multiprocessing
import sys


def main():
    multiprocessing.freeze_support()
    if '--diagnostics' in sys.argv:
        from .diagnostics import report
        print(report())
        return
    if sys.platform != 'win32' and '--demo' not in sys.argv:
        raise SystemExit('AirHand targets Windows 10/11 x64. Use --demo for a UI preview on other platforms.')
    from .app import run
    run(demo='--demo' in sys.argv)


if __name__ == '__main__':
    main()
