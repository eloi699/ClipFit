import sys
import subprocess
from imageio_ffmpeg import get_ffmpeg_exe
subprocess.check_call([sys.executable,'-m','PyInstaller','--noconfirm','--windowed',
                       '--name','ClipFit','--add-binary',get_ffmpeg_exe()+':imageio_ffmpeg/binaries','app.py'])
