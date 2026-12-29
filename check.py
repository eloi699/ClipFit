import threading
from pathlib import Path
from tempfile import TemporaryDirectory
from engine import compress, run, LIMIT

stop = threading.Event()
with TemporaryDirectory() as d:
    src, dst = Path(d)/'clip.mov', Path(d)/'result.mp4'
    assert not run(['-f','lavfi','-i','testsrc2=size=480x640:rate=24','-f','lavfi',
                    '-i','sine','-t','3','-c:v','libx264',str(src)],stop)[0]
    compress(src, dst, stop, lambda *args: None)
    assert dst.stat().st_size == LIMIT
    code, info = run(['-xerror','-i',str(dst),'-f','null','-'],stop)
    assert not code and 'Video: h264' in info and 'Audio: aac' in info

    # Only use a real clipboard on disposable GitHub runners.
    import os
    if os.environ.get('GITHUB_ACTIONS') == 'true':
        import app
        gui = app.QApplication([])
        app.copy_file(dst)
        gui.processEvents()
        assert app.copied_file().samefile(dst)
        key = app.Hotkey(lambda: None)
        key.close()
