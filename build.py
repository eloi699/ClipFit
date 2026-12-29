import sys
import subprocess
from imageio_ffmpeg import get_ffmpeg_exe
subprocess.check_call([sys.executable,'-m','PyInstaller','--noconfirm','--windowed','--osx-bundle-identifier','io.github.eloi699.ClipFit',
                       '--name','ClipFit','--add-binary',get_ffmpeg_exe()+':imageio_ffmpeg/binaries','app.py'])
if sys.platform == 'darwin':
    subprocess.check_call(['/usr/libexec/PlistBuddy','-c','Add :LSUIElement bool true',
                           'dist/ClipFit.app/Contents/Info.plist'])
    subprocess.check_call(['codesign','--force','--sign','-','dist/ClipFit.app'])
