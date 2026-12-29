import os
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from imageio_ffmpeg import get_ffmpeg_exe

LIMIT = 20_000_000


def run(args, stop, progress=None):
    cmd = [get_ffmpeg_exe(), '-hide_banner', '-nostdin', '-protocol_whitelist', 'file,pipe', *args]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding='utf8', errors='replace',
                          creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)) as proc:
        log = []
        for line in proc.stdout:
            if stop.is_set():
                proc.kill()
                raise InterruptedError
            if progress and line.startswith('out_time_us='):
                value = line.strip().split('=')[1]
                if value.isdigit():
                    progress(int(value) / 1e6)
            elif not progress:
                log.append(line)
        return proc.wait(), ''.join(log)


def finish(path, limit=LIMIT):
    # A top-level ISO BMFF free box has an 8-byte header.
    gap = limit - path.stat().st_size
    if gap == 0:
        return True
    if gap < 8 or gap == limit:
        return False
    with path.open('ab') as out:
        out.write(struct.pack('>I4s', gap, b'free'))
        out.truncate(limit)
    return path.stat().st_size == limit


def compress(src, dst, stop, update, limit=LIMIT):
    if dst.exists():
        raise ValueError('Elige un nombre que esté disponible.')
    _, info = run(['-i', str(src)], stop)
    match = re.search(r'Duration: (\d+):(\d+):([\d.]+)', info)
    if not match or 'Video:' not in info:
        raise ValueError('No se pudo leer el vídeo.')
    h, m, s = map(float, match.groups())
    duration = h*3600 + m*60 + s
    if not duration:
        raise ValueError('Duración no válida.')
    budget = int(limit * .008 / duration)
    audio = (128 if budget >= 900 else 64 if budget >= 320 else 32) if 'Audio:' in info else 0
    rate = int(budget * .95) - audio - 12
    if rate < 60:
        raise ValueError('Vídeo demasiado largo. Recorta el clip primero.')
    side = next(size for threshold, size in [(4500,1920),(1800,1280),(850,960),
                (430,720),(200,480),(0,320)] if rate >= threshold)
    vf = (f"scale=w='min(iw,{side})':h='min(ih,{side})':"
          "force_original_aspect_ratio=decrease:force_divisible_by=2:flags=fast_bilinear,format=yuv420p")
    hardware = ['h264_videotoolbox'] if sys.platform == 'darwin' else ['h264_nvenc','h264_qsv','h264_amf']
    with tempfile.TemporaryDirectory(dir=dst.parent) as folder:
        tmp = Path(folder) / 'video.mp4'
        for codec in hardware + ['libx264']*3:
            if stop.is_set():
                raise InterruptedError
            software = codec == 'libx264'
            label = 'Comprimiendo' if software else 'Aceleración por hardware'
            update(label, 0)
            extra = ['-preset','veryfast'] if software else []
            args = ['-loglevel','error','-y','-i',str(src),'-map','0:V:0','-map','0:a:0?',
                    '-map_metadata','-1','-map_chapters','-1','-vf',vf,'-fpsmax',
                    '30' if rate >= 430 else '20','-c:v',codec,*extra,'-b:v',f'{rate}k',
                    '-maxrate',f'{rate}k','-bufsize',f'{rate}k','-c:a','aac','-ac','2',
                    '-b:a',f'{audio or 64}k','-progress','pipe:1','-nostats',str(tmp)]
            code, _ = run(args, stop, lambda t: update(label, min(99, t*100/duration)))
            if code:
                if software:
                    break
                continue
            if stop.is_set():
                raise InterruptedError
            if finish(tmp, limit):
                try:
                    os.link(tmp, dst)
                except OSError:
                    import shutil
                    with dst.open('xb') as out, tmp.open('rb') as data:
                        shutil.copyfileobj(data, out)
                return
            rate = max(40, int(rate * .93 * limit / tmp.stat().st_size))
    raise ValueError('No se pudo comprimir el vídeo. Prueba con otro clip.')
