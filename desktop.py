"""OS integration. Only the registered shortcut is received."""
import ctypes as c
import plistlib
import subprocess
import sys
from pathlib import Path

MAC = sys.platform == 'darwin'
SHORTCUT = '⌘ ⇧ D' if MAC else 'Ctrl + Shift + D'
AGENT = Path.home() / 'Library/LaunchAgents/io.github.eloi699.ClipFit.plist'
RUN = r'Software\Microsoft\Windows\CurrentVersion\Run'


def startup(enabled=None):
    cmd = [sys.executable]
    if not getattr(sys, 'frozen', False):
        cmd.append(str(Path(__file__).with_name('app.py').resolve()))
    cmd.append('--background')
    if MAC:
        if enabled is None:
            return AGENT.exists()
        if enabled:
            AGENT.parent.mkdir(parents=True, exist_ok=True)
            data = dict(Label=AGENT.stem, ProgramArguments=cmd, RunAtLoad=True)
            AGENT.write_bytes(plistlib.dumps(data))
        else:
            AGENT.unlink(missing_ok=True)
    else:
        import winreg
        access = winreg.KEY_READ if enabled is None else winreg.KEY_SET_VALUE
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN, 0, access) as key:
            try:
                if enabled is None:
                    return bool(winreg.QueryValueEx(key, 'ClipFit')[0])
                if enabled:
                    winreg.SetValueEx(key, 'ClipFit', 0, winreg.REG_SZ, subprocess.list2cmdline(cmd))
                else:
                    winreg.DeleteValue(key, 'ClipFit')
            except FileNotFoundError:
                return False


if MAC:
    carbon = c.CDLL('/System/Library/Frameworks/Carbon.framework/Carbon')
    ptr = c.c_void_p
    carbon.GetApplicationEventTarget.restype = ptr

    class Pair(c.Structure):
        _fields_ = [('kind', c.c_uint32), ('number', c.c_uint32)]

    class Hotkey:
        def __init__(self, callback):
            self.key = ptr()
            self.handler = ptr()
            self.fn = c.CFUNCTYPE(c.c_int32, ptr, ptr, ptr)(lambda *_: callback() or 0)
            target = ptr(carbon.GetApplicationEventTarget())
            spec = Pair(int.from_bytes(b'keyb','big'), 5)
            if carbon.InstallEventHandler(target, self.fn, 1, c.byref(spec), None,
                                          c.byref(self.handler)):
                raise RuntimeError
            ident = Pair(int.from_bytes(b'ClFt','big'), 1)
            if carbon.RegisterEventHotKey(2, 0x300, ident, target, 1, c.byref(self.key)):
                carbon.RemoveEventHandler(self.handler)
                raise RuntimeError

        def close(self):
            carbon.UnregisterEventHotKey(self.key)
            carbon.RemoveEventHandler(self.handler)
else:
    from ctypes.wintypes import MSG
    from PySide6.QtCore import QAbstractNativeEventFilter, QCoreApplication

    class Hotkey(QAbstractNativeEventFilter):
        def __init__(self, callback):
            super().__init__()
            self.callback = callback
            if not c.windll.user32.RegisterHotKey(None, 413, 0x4006, ord('D')):
                raise RuntimeError
            QCoreApplication.instance().installNativeEventFilter(self)

        def nativeEventFilter(self, kind, message):
            if bytes(kind) == b'windows_dispatcher_MSG':
                msg = MSG.from_address(int(message))
                if msg.message == 0x312 and msg.wParam == 413:
                    self.callback()
                    return True, 0
            return False, 0

        def close(self):
            QCoreApplication.instance().removeNativeEventFilter(self)
            c.windll.user32.UnregisterHotKey(None, 413)
