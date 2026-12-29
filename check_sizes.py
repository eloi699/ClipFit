import sys, time, tempfile, shutil
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QSettings, QTimer, Qt
from PySide6.QtWidgets import QApplication
import app
from desktop import MAC

gui=QApplication([])
gui.setQuitOnLastWindowClosed(False)
with tempfile.TemporaryDirectory() as folder, patch.object(app,'Hotkey',return_value=None), patch.object(app,'copy_file'):
    src=Path(folder)/'Video.mp4'
    shutil.copyfile(sys.argv[1],src)
    settings=QSettings(str(Path(folder)/'settings.ini'),QSettings.IniFormat)
    with patch.object(app,'QSettings',return_value=settings):
        c=app.ClipFit()
        assert c.target_mb==20
        c.size_options[10].trigger()
        assert c.target_mb==10 and c.size_options[10].isChecked()
        def accept_custom():
            w=gui.activeModalWidget()
            w.setIntValue(13)
            w.accept()
        QTimer.singleShot(150,accept_custom)
        c.custom_size()
        assert c.target_mb==13
        assert QSettings(settings.fileName(), QSettings.IniFormat).value('targetMB',type=int)==13
        z=c.zone
        z.pin()
        gui.processEvents()
        if MAC:
            import objc, AppKit
            ns=objc.objc_object(c_void_p=int(z.winId())).window()
            print('Native window',ns.hidesOnDeactivate(),ns.canHide(),ns.level(),ns.collectionBehavior(),flush=True)
            assert not ns.hidesOnDeactivate() and not ns.canHide()
            assert ns.collectionBehavior() & AppKit.NSWindowCollectionBehaviorCanJoinAllSpaces
            assert ns.collectionBehavior() & AppKit.NSWindowCollectionBehaviorFullScreenAuxiliary
            assert z.testAttribute(Qt.WA_MacAlwaysShowToolWindow)
        for mb in (13,5):
            c.set_size(mb)
            z.state('busy')
            c.start(src,dropped=True)
            assert not c.sizes.isEnabled()
            c.set_size(50)
            assert c.target_mb==mb
            end=time.monotonic()+60
            while c.busy and time.monotonic()<end:
                gui.processEvents()
                time.sleep(.02)
            assert z.ready and z.ready.stat().st_size==mb*1000000, z.detail
            assert z.ready.name==f'Video - {mb} MB.mp4'
            assert c.sizes.isEnabled()
            import subprocess
            from engine import get_ffmpeg_exe
            subprocess.run([get_ffmpeg_exe(),'-v','error','-xerror','-i',str(z.ready),'-f','null','-'],check=True)
            print('PASS',z.ready.name,z.ready.stat().st_size,flush=True)
        c.quit()
