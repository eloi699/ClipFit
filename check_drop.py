from pathlib import Path
import tempfile
import shutil
import sys
import time
from unittest.mock import patch
from PySide6.QtCore import QPointF, QEvent
from PySide6.QtGui import QDragEnterEvent,QDropEvent
import app as a
import dropzone
from PySide6.QtCore import QRect

gui=a.QApplication([])
gui.setQuitOnLastWindowClosed(False)
with tempfile.TemporaryDirectory() as folder, patch.object(a,'copy_file') as clipboard, patch.object(a,'Hotkey',return_value=None):
    c=a.ClipFit()
    z=c.zone
    z.timer.stop()
    with patch.object(z.watch,'poll',return_value=False):
        z.tick()
        assert not z.isVisible()
    with patch.object(z.watch,'poll',return_value=True):
        z.tick()
        gui.processEvents()
        assert z.isVisible()
    pos=z.geometry()
    def drop(src):
        data=a.QMimeData()
        data.setUrls([a.QUrl.fromLocalFile(str(src))])
        for cls,point in [(QDragEnterEvent,a.QPoint(25,25)),(QDropEvent,QPointF(25,25))]:
            event=cls(point,a.Qt.CopyAction,data,a.Qt.LeftButton,a.Qt.NoModifier)
            gui.sendEvent(z,event)
            assert event.isAccepted()
    src=Path(folder)/'clip demo.mp4'
    shutil.copyfile(sys.argv[1],src)
    z.grab().save('../before.png')
    start=time.monotonic()
    drop(src)
    while c.busy and time.monotonic()-start<90:
        gui.processEvents()
        time.sleep(.025)
    assert z.mode=='ready' and z.ready.stat().st_size==20000000,(z.mode,z.detail)
    assert z.geometry()==pos and z.isVisible()
    print('Ready',round(time.monotonic()-start,2),z.geometry(),flush=True)
    z.grab().save('../after.png')
    class Drag:
        def __init__(self,parent):pass
        def setMimeData(self,data):self.data=data
        def setPixmap(self,p):pass
        def setHotSpot(self,p):pass
        def deleteLater(self):pass
        def exec(self,action):
            assert not z.acceptDrops() and z.windowOpacity()==0 and action==a.Qt.CopyAction
            assert Path(self.data.urls()[0].toLocalFile())==z.ready
            return result
    with patch.object(dropzone,'QDrag',Drag):
        result=a.Qt.IgnoreAction
        z.export()
        gui.processEvents()
        assert z.mode=='ready' and z.isVisible() and z.geometry()==pos
        result=a.Qt.CopyAction
        z.export()
        assert not z.isVisible() and z.mode=='idle'
    z.pin()
    small=c.last
    drop(small)
    assert z.ready==small and z.mode=='ready'
    z.dismiss()
    assert not z.isVisible()
    clipboard.assert_not_called()
    c.quit()
    print('PASS')
