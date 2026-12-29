import os
import subprocess
import sys
import threading
from pathlib import Path

from PySide6.QtCore import (QMimeData, QObject, QUrl, Signal, Qt,
                            QLockFile, QStandardPaths)
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap, QPolygon
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication, QFileDialog, QMenu, QMessageBox, QSystemTrayIcon
from desktop import MAC, SHORTCUT, Hotkey, startup
from engine import compress, LIMIT

EXT = 'mp4 mov mkv avi webm m4v mpg mpeg ts mts m2ts wmv flv 3gp ogv vob'.split()


def icon(busy=False):
    pix = QPixmap(64, 64)
    pix.fill(Qt.transparent)
    with QPainter(pix) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#ffc857' if busy else '#76ebc3'))
        p.drawRoundedRect(2, 2, 60, 60, 17, 17)
        p.setBrush(QColor('#121929'))
        p.drawPolygon(QPolygon([QPoint(24,16), QPoint(49,32), QPoint(24,48)]))
    return QIcon(pix)


def copied_file():
    data = QApplication.clipboard().mimeData()
    urls = data.urls() if data else []
    if len(urls) == 1 and urls[0].isLocalFile():
        return Path(urls[0].toLocalFile())


def copy_file(path):
    data = QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(path))])
    QApplication.clipboard().setMimeData(data)


def destination(src):
    dst = src.with_name(src.stem + ' - 20 MB.mp4')
    n = 2
    while dst.exists():
        dst = src.with_name(f'{src.stem} - 20 MB ({n}).mp4')
        n += 1
    return dst


class ClipFit(QObject):
    finished = Signal(object, str)
    progress = Signal(str, float)
    shortcut = Signal()

    def __init__(self):
        super().__init__()
        self.stop = threading.Event()
        self.busy = self.exiting = False
        self.last = self.hotkey = None
        self.tray = QSystemTrayIcon(icon(), self)
        self.menu = QMenu()
        self.status = self.menu.addAction('ClipFit  ·  20 MB')
        self.status.setEnabled(False)
        self.menu.addSeparator()
        self.paste = self.menu.addAction('Comprimir vídeo copiado    ' + SHORTCUT, self.pasted)
        self.pick = self.menu.addAction('Elegir vídeo…', self.choose)
        self.cancel = self.menu.addAction('Cancelar compresión', self.stop.set)
        self.cancel.setVisible(False)
        self.copy = self.menu.addAction('Volver a copiar resultado', self.recopy)
        self.show = self.menu.addAction('Mostrar en carpeta', self.reveal)
        for action in (self.copy, self.show):
            action.setEnabled(False)
        self.menu.addSeparator()
        self.auto = self.menu.addAction('Abrir al iniciar sesión')
        self.auto.setCheckable(True)
        try:
            self.auto.setChecked(startup())
        except OSError:
            self.auto.setEnabled(False)
        self.auto.triggered.connect(self.toggle)
        self.menu.addAction('Salir de ClipFit', self.quit)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self.activate)
        self.finished.connect(self.done)
        self.progress.connect(self.update)
        self.shortcut.connect(self.pasted, Qt.QueuedConnection)
        self.tray.show()
        self.update('ClipFit · 20 MB')
        try:
            self.hotkey = Hotkey(self.shortcut.emit)
        except RuntimeError:
            self.paste.setText('Comprimir vídeo copiado')
            self.notify('Atajo ocupado. Usa el menú de ClipFit.')

    def activate(self, reason):
        if not MAC and reason == QSystemTrayIcon.Trigger:
            self.menu.popup(self.tray.geometry().center())

    def toggle(self, checked):
        try:
            startup(checked)
        except OSError:
            self.auto.setChecked(not checked)
            self.notify('No se pudo cambiar el inicio automático.')

    def update(self, msg, pct=None):
        text = msg if pct is None else f'{msg} · {int(pct)} %'
        self.status.setText(text)
        self.tray.setToolTip(text)

    def notify(self, msg):
        self.update(msg)
        self.tray.showMessage('ClipFit', msg, QSystemTrayIcon.Information, 3500)

    def choose(self):
        filters = 'Vídeos (' + ' '.join('*.'+s for s in EXT) + ')'
        name, _ = QFileDialog.getOpenFileName(None, 'Elegir vídeo', '', filters)
        if name:
            self.start(Path(name))

    def pasted(self):
        if not self.busy:
            self.start(copied_file(), True)

    def start(self, src, pasted=False):
        if self.busy:
            return
        try:
            if not src or src.suffix.lower()[1:] not in EXT or not src.is_file():
                self.notify('Copia un solo archivo de vídeo local.')
                return
            if src.stat().st_size <= LIMIT:
                self.done(src, 'Ya cabe en 20 MB')
                return
            dst = destination(src)
        except OSError:
            self.notify('No se puede acceder al archivo.')
            return
        self.source = src if pasted else None
        self.busy = True
        self.stop.clear()
        self.pick.setEnabled(False)
        self.paste.setEnabled(False)
        self.cancel.setVisible(True)
        self.tray.setIcon(icon(True))
        self.update('Analizando vídeo…')
        threading.Thread(target=self.worker, args=(src, dst)).start()

    def worker(self, src, dst):
        try:
            compress(src, dst, self.stop, self.progress.emit)
            self.finished.emit(dst, '20 MB')
        except InterruptedError:
            self.finished.emit(None, 'Cancelado')
        except Exception as exc:
            self.finished.emit(None, str(exc))

    def done(self, path, text):
        changed = self.busy and self.source and copied_file() != self.source
        self.busy = False
        self.pick.setEnabled(True)
        self.paste.setEnabled(True)
        self.cancel.setVisible(False)
        self.tray.setIcon(icon())
        if self.exiting:
            self.quit()
            return
        if path:
            self.last = path
            self.copy.setEnabled(True)
            self.show.setEnabled(True)
            if changed:
                self.notify('Guardado. Usa «Volver a copiar resultado».')
                return
            copy_file(path)
            text += ' · Copiado para pegar'
        self.notify(text)

    def recopy(self):
        if self.last.is_file():
            copy_file(self.last)
            self.notify('Vídeo copiado')
        else:
            self.notify('Ya no se encuentra el archivo.')

    def reveal(self):
        if MAC:
            subprocess.Popen(['open', '-R', str(self.last)])
        else:
            os.startfile(self.last.parent)

    def quit(self):
        if self.busy:
            self.exiting = True
            self.stop.set()
            return
        if self.hotkey:
            self.hotkey.close()
        self.tray.hide()
        QApplication.quit()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName('ClipFit')
    folder = Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    folder.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(folder / 'instance.lock'))
    if not lock.tryLock(0):
        if '--background' not in sys.argv:
            QMessageBox.information(None,'ClipFit','ClipFit ya está en la barra del sistema.')
        sys.exit()
    controller = ClipFit()
    if '--background' not in sys.argv and controller.hotkey:
        controller.notify(f'Copia un vídeo y pulsa {SHORTCUT}.')
    app.exec()
    lock.unlock()
