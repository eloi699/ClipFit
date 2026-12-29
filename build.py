import os
import sys
import subprocess
from imageio_ffmpeg import get_ffmpeg_exe
identity = os.environ.get('CLIPFIT_SIGN_ID') if sys.platform == 'darwin' else None
sign_args = ['--codesign-identity', identity] if identity else []
subprocess.check_call([sys.executable,'-m','PyInstaller','--noconfirm',*sign_args,'--windowed','--osx-bundle-identifier','io.github.eloi699.ClipFit',
                       '--name','ClipFit','--add-binary',get_ffmpeg_exe()+':imageio_ffmpeg/binaries','app.py'])
if sys.platform == 'darwin':
    subprocess.check_call(['/usr/libexec/PlistBuddy','-c','Add :LSUIElement bool true',
                           'dist/ClipFit.app/Contents/Info.plist'])
    options = ['--options', 'runtime', '--timestamp'] if identity else []
    subprocess.check_call(['codesign', '--force', *options, '--sign',
                           identity or '-', 'dist/ClipFit.app'])

if os.environ.get('GITHUB_ACTIONS') == 'true':
    import time
    from desktop import Hotkey
    from PySide6.QtWidgets import QApplication
    gui = QApplication([])
    exe = 'dist/ClipFit.app/Contents/MacOS/ClipFit' if sys.platform == 'darwin' else 'dist/ClipFit/ClipFit.exe'
    proc = subprocess.Popen([exe,'--background'])
    try:
        for i in range(30):
            time.sleep(1)
            assert proc.poll() is None, 'ClipFit exited during startup'
            try:
                key = Hotkey(lambda: None)
            except RuntimeError:
                break
            key.close()
        else:
            raise RuntimeError('Shortcut not registered by ClipFit')
    finally:
        proc.terminate()
        proc.wait(timeout=15)
