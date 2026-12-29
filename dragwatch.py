"""Recognize file drags without polling the general clipboard or reading chats."""
from time import monotonic
from PySide6.QtGui import QCursor, QGuiApplication
from desktop import MAC


def drag_screen():
    screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
    return screen.availableGeometry()


if MAC:
    import AppKit
    import Quartz

    def configure_panel(widget):
        import objc
        view = objc.objc_object(c_void_p=int(widget.winId()))
        window = view.window()
        window.setHidesOnDeactivate_(False)
        window.setCanHide_(False)
        window.setLevel_(AppKit.NSFloatingWindowLevel)
        behavior = window.collectionBehavior()
        behavior &= ~(AppKit.NSWindowCollectionBehaviorMoveToActiveSpace |
                      AppKit.NSWindowCollectionBehaviorFullScreenPrimary |
                      AppKit.NSWindowCollectionBehaviorFullScreenNone)
        window.setCollectionBehavior_(behavior |
            AppKit.NSWindowCollectionBehaviorCanJoinAllSpaces |
            AppKit.NSWindowCollectionBehaviorFullScreenAuxiliary)

    class DragWatch:
        def __init__(self):
            self.board = AppKit.NSPasteboard.pasteboardWithName_(AppKit.NSPasteboardNameDrag)
            self.reset()

        def reset(self):
            self.serial = self.board.changeCount()
            self.pending = self.candidate = False
            self.started = 0
            self.released = None

        def poll(self):
            serial = self.board.changeCount()
            now = monotonic()
            if serial != self.serial:
                self.serial = serial
                self.started = now
                self.pending = True
            if self.pending:
                # A drag can start before Finder has published all pasteboard types.
                types = self.board.types() or ()
                if 'public.file-url' in types or 'NSFilenamesPboardType' in types:
                    self.pending = False
                    self.candidate = True
                elif now-self.started > .5:
                    self.pending = False
            if self.candidate:
                # Focus and Space changes can temporarily clear the drag board
                # or leave the application-local button state stale.
                pressed = Quartz.CGEventSourceButtonState(
                    Quartz.kCGEventSourceStateCombinedSessionState, Quartz.kCGMouseButtonLeft)
                if pressed or AppKit.NSEvent.pressedMouseButtons() & 1:
                    self.released = None
                elif self.released is None:
                    self.released = now
                elif now-self.released > .35 and now-self.started > .55:
                    self.reset()
            return self.candidate

else:
    import ctypes as c
    from ctypes import wintypes as wt
    from PySide6.QtCore import QPoint
    user = c.windll.user32
    user.WindowFromPoint.restype = wt.HWND
    user.WindowFromPoint.argtypes = [wt.POINT]
    user.GetAncestor.restype = wt.HWND
    user.GetAncestor.argtypes = [wt.HWND, wt.UINT]
    user.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, c.c_int]

    def configure_panel(widget):
        pass

    class DragWatch:
        # Windows exposes the actual file list only on entering the drop target.
        def __init__(self):
            self.reset()

        def reset(self):
            self.origin = None
            self.eligible = self.moving = False

        def poll(self):
            if not user.GetAsyncKeyState(1) & 0x8000:
                self.reset()
                return False
            point = QCursor.pos()
            if self.origin is None:
                self.origin = QPoint(point)
                pt = wt.POINT()
                user.GetCursorPos(c.byref(pt))
                hwnd = user.GetAncestor(user.WindowFromPoint(pt), 2)
                name = c.create_unicode_buffer(256)
                user.GetClassNameW(hwnd, name, len(name))
                self.eligible = name.value in ('CabinetWClass','ExploreWClass','WorkerW','Progman')
            if self.eligible and (point-self.origin).manhattanLength()>14:
                self.moving = True
            return self.moving
