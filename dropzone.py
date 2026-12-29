from pathlib import Path
from time import monotonic
from PySide6.QtCore import QTimer, Qt, QRect, QRectF, QPoint, QMimeData, QUrl
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QDrag, QCursor, QPolygon
from PySide6.QtWidgets import QApplication, QWidget, QPushButton
from dragwatch import DragWatch, drag_screen, configure_panel


class DropZone(QWidget):
    def __init__(self, controller, extensions):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint |
                         Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_MacAlwaysShowToolWindow)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAcceptDrops(True)
        self.setFixedSize(364, 126)
        self.setWindowTitle('ClipFit · Zona flotante')
        self.controller = controller
        self.extensions = extensions
        self.watch = DragWatch()
        self.close_btn = QPushButton('×',self)
        self.close_btn.setGeometry(329,9,26,26)
        self.close_btn.setCursor(Qt.PointingHandCursor)
        self.close_btn.setStyleSheet('QPushButton{color:#bbcadb;font-size:20px;border:0;border-radius:12px}'
                                     'QPushButton:hover{background:#374251;color:white}')
        self.close_btn.clicked.connect(self.dismiss)
        self.ready = self.press = None
        self.mode = 'idle'
        self.pinned = self.hover = False
        self.last_seen = 0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(45)

    def state(self, mode, detail='', pct=0):
        self.mode,self.detail,self.pct = mode,detail,pct
        self.close_btn.setAccessibleName('Cancelar compresión' if mode=='busy' else 'Cerrar')
        self.setCursor(Qt.OpenHandCursor if mode=='ready' else Qt.ArrowCursor)
        self.setAccessibleName('ClipFit '+detail)
        self.update()

    def display(self, point):
        screen = QApplication.screenAt(point) or QApplication.primaryScreen()
        available = screen.availableGeometry()
        pos = point-self.rect().center()
        pos.setX(max(available.left(),min(pos.x(),available.right()-self.width())))
        pos.setY(max(available.top(),min(pos.y(),available.bottom()-self.height())))
        self.move(pos)
        self.last_seen = monotonic()
        self.state('waiting','Suelta aquí tu vídeo')
        self.show()
        self.raise_()

    def showEvent(self, event):
        super().showEvent(event)
        # Qt can reset NSPanel flags on each show, including cancelled exports.
        configure_panel(self)

    def pin(self):
        if self.mode in ('busy','ready') or self.controller.busy:
            self.raise_()
            return
        self.pinned = True
        self.display(drag_screen().center())

    def tick(self):
        if self.pinned or self.controller.busy or self.mode not in ('idle','waiting'):
            return
        if self.watch.poll():
            self.last_seen = monotonic()
            screen = drag_screen()
            if self.mode == 'idle' or not screen.contains(self.geometry().center()):
                # Fixed target on each monitor, clear of the menu bar and cursor.
                center = QPoint(screen.center().x(), screen.top()+110)
                if self.rect().adjusted(-12,-12,12,12).translated(center-self.rect().center()).contains(QCursor.pos()):
                    center.setY(screen.center().y())
                self.display(center)
        elif self.mode == 'waiting' and monotonic()-self.last_seen > .25:
            self.dismiss()

    def dismiss(self):
        if self.mode=='export':
            return
        if self.mode=='busy':
            self.controller.stop.set()
            return
        self.hide()
        self.ready = self.press = None
        self.hover = self.pinned = False
        self.watch.reset()
        self.state('idle')

    def file(self,event):
        urls = event.mimeData().urls()
        if len(urls)==1 and urls[0].isLocalFile():
            path=Path(urls[0].toLocalFile())
            if path.suffix[1:].lower() in self.extensions and path.is_file():
                return path

    def dragEnterEvent(self,event):
        if self.mode=='waiting' and not self.controller.busy and self.file(event):
            self.hover = True
            self.update()
            event.setDropAction(Qt.CopyAction)
            event.accept()

    def dragMoveEvent(self,event):
        if self.mode=='waiting' and self.hover:
            event.setDropAction(Qt.CopyAction)
            event.accept()

    def dragLeaveEvent(self,event):
        self.hover=False
        self.update()
        event.accept()

    def dropEvent(self,event):
        path=self.file(event)
        if not path or self.controller.busy or self.mode!='waiting':
            return
        event.setDropAction(Qt.CopyAction)
        event.accept()
        self.hover = self.pinned = False
        self.state('busy','Preparando vídeo…')
        self.controller.start(path, dropped=True)

    def status(self,text,pct=None):
        if self.mode=='busy':
            self.state('busy',text,pct or 0)

    def finish(self,path,text):
        if self.mode!='busy':
            return
        if not path:
            if text=='Cancelado':
                self.state('idle')
                self.dismiss()
            else:
                self.state('error',text)
            return
        self.ready=path
        self.state('ready',path.name)

    def mousePressEvent(self,event):
        if self.ready and event.button()==Qt.LeftButton:
            self.press=event.position().toPoint()
            event.accept()

    def mouseReleaseEvent(self,event):
        self.press=None

    def mouseMoveEvent(self,event):
        if self.press is None or self.mode!='ready' or not event.buttons() & Qt.LeftButton:
            return
        if (event.position().toPoint()-self.press).manhattanLength()<QApplication.startDragDistance():
            return
        self.press=None
        self.export()

    def export(self):
        if not self.ready or not self.ready.is_file():
            self.ready=None
            self.state('error','El vídeo se ha movido o eliminado.')
            return
        data=QMimeData()
        data.setUrls([QUrl.fromLocalFile(str(self.ready))])
        drag=QDrag(self)
        drag.setMimeData(data)
        drag.setPixmap(self.grab(QRect(14,32,308,70)).scaledToWidth(225,Qt.SmoothTransformation))
        drag.setHotSpot(QPoint(24,22))
        self.mode='export'
        # Keep the native source window alive throughout the OS drag session.
        self.setWindowOpacity(0.0)
        self.setAcceptDrops(False)
        try:
            result=drag.exec(Qt.CopyAction)
        finally:
            self.watch.reset()
            drag.deleteLater()
            self.setAcceptDrops(True)
            self.setWindowOpacity(1.0)
        self.mode='ready'
        if result==Qt.IgnoreAction:
            self.state('ready',self.ready.name)
            self.show()
            self.raise_()
        else:
            self.dismiss()

    def paintEvent(self,event):
        if self.mode not in ('waiting','busy','ready','error'):
            return
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            accent=QColor('#ffac9f' if self.mode=='error' else '#7af0cd')
            p.setBrush(QColor('#193b3c' if self.hover else '#141d2c'))
            p.setPen(QPen(accent if self.hover or self.mode=='ready' else QColor('#506179'),1.6,
                          Qt.DashLine if self.mode=='waiting' else Qt.SolidLine))
            p.drawRoundedRect(QRectF(1,1,362,124),20,20)
            def label(x,y,w,h,text,size,color,bold=False):
                font=QFont(self.font())
                font.setPixelSize(size)
                if bold:font.setWeight(QFont.DemiBold)
                p.setFont(font)
                p.setPen(QColor(color))
                p.drawText(QRect(x,y,w,h),Qt.AlignLeft|Qt.AlignVCenter,
                           p.fontMetrics().elidedText(text,Qt.ElideMiddle,w))
            ready=self.mode=='ready'
            label(20,12,300,21,'CLIPFIT     /     '+('LISTO' if ready else f'{self.controller.target_mb} MB'),12,accent,True)
            p.setPen(Qt.NoPen)
            p.setBrush(accent)
            p.drawRoundedRect(QRectF(20,44,48,48),13,13)
            ink=QColor('#10212e')
            if ready:
                p.setBrush(ink)
                p.drawPolygon(QPolygon([QPoint(39,57),QPoint(55,68),QPoint(39,79)]))
            else:
                p.setPen(QPen(ink,3,Qt.SolidLine,Qt.RoundCap))
                p.drawLine(44,56,44,73)
                p.drawLine(36,66,44,74)
                p.drawLine(52,66,44,74)
                p.drawLine(34,80,54,80)
            title={'waiting':'Suelta aquí tu vídeo','busy':'Comprimiendo…',
                   'ready':'Arrastra el vídeo al chat','error':'No se pudo comprimir'}[self.mode]
            label(83,42,270,24,title,18,'#ffffff',True)
            sub='Se guardará junto al original' if self.mode=='waiting' else self.detail
            if ready:
                try:
                    sub=f'{self.ready.stat().st_size/1e6:g} MB   ·   {self.ready.name}'
                except OSError:
                    sub='Archivo no disponible'
            label(83,70,260,21,sub,13,'#c0cfe2')
            if self.mode=='busy':
                p.setPen(Qt.NoPen)
                p.setBrush(QColor('#34455c'))
                p.drawRoundedRect(QRectF(20,105,324,5),2,2)
                p.setBrush(accent)
                p.drawRoundedRect(QRectF(20,105,3.24*self.pct,5),2,2)
