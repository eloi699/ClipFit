from unittest.mock import patch, Mock
import dragwatch as d

if d.MAC:
    board=Mock()
    board.changeCount.return_value=5
    with patch.object(d,'Quartz') as quartz, patch.object(d,'AppKit') as app, patch.object(d,'monotonic') as clock:
        app.NSPasteboard.pasteboardWithName_.return_value=board
        app.NSEvent.pressedMouseButtons.return_value=1
        monitor=d.DragWatch()
        clock.return_value=0
        assert not monitor.poll()
        board.types.return_value=['public.utf8-plain-text']
        board.changeCount.return_value+=1
        assert not monitor.poll()
        clock.return_value=1
        assert not monitor.poll()
        board.changeCount.return_value+=1
        board.types.return_value=[]
        assert not monitor.poll()
        board.types.return_value=['public.file-url']
        assert monitor.poll()
        clock.return_value=6
        assert monitor.poll()
        app.NSEvent.pressedMouseButtons.return_value=0
        board.types.return_value=[]
        board.changeCount.return_value+=1
        quartz.CGEventSourceButtonState.return_value=True
        assert monitor.poll()
        clock.return_value=9
        assert monitor.poll()
        quartz.CGEventSourceButtonState.return_value=False
        assert monitor.poll()
        clock.return_value=9.6
        assert not monitor.poll()
        board.types.return_value=['public.file-url']
        app.NSEvent.pressedMouseButtons.return_value=1
        assert not monitor.poll()
        board.changeCount.return_value+=1
        assert monitor.poll()
        monitor.reset()
        assert not monitor.poll()
        print('PASS: text ignored, delayed file drag, release, repeat, reset')
