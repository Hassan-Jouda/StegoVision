from PySide6.QtCore import Qt, Signal, QThread
from PySide6.QtGui import QImage, QPixmap, QPainter
from PySide6.QtWidgets import QGraphicsView, QGraphicsScene


class Worker(QThread):
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, fn, parent):
        super().__init__(parent)
        self.fn = fn

    def run(self):
        try:
            self.done.emit(self.fn())
        except Exception as e:
            self.failed.emit(str(e))


class Preview(QGraphicsView):
    picked = Signal(int,int)
    moved = Signal(float,float,float)

    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setMinimumSize(110,115)
        self.zoom = 1.

    def show_image(self, image):
        self.scene().clear()
        rgb = image.convert("RGB")
        pix = QImage(rgb.tobytes(),rgb.width,rgb.height,rgb.width*3,QImage.Format.Format_RGB888).copy()
        self.scene().addPixmap(QPixmap.fromImage(pix))
        self.scene().setSceneRect(0,0,rgb.width,rgb.height)
        self.zoom=1.
        self.fit()

    def fit(self):
        if self.scene().items():
            self.fitInView(self.sceneRect(),Qt.AspectRatioMode.KeepAspectRatio)

    def resizeEvent(self,e):
        super().resizeEvent(e)
        if self.zoom==1:
            self.fit()

    def wheelEvent(self,e):
        factor=1.25 if e.angleDelta().y()>0 else .8
        next_zoom=max(1.,min(32.,self.zoom*factor))
        self.scale(next_zoom/self.zoom,next_zoom/self.zoom)
        self.zoom=next_zoom
        self.sync()

    def sync(self):
        point=self.mapToScene(self.viewport().rect().center())
        self.moved.emit(self.zoom,point.x(),point.y())

    def follow(self,zoom,x,y):
        self.scale(zoom/self.zoom,zoom/self.zoom)
        self.zoom=zoom
        self.centerOn(x,y)

    def mousePressEvent(self,e):
        point=self.mapToScene(e.position().toPoint())
        if self.sceneRect().contains(point):
            self.picked.emit(int(point.x()),int(point.y()))
        super().mousePressEvent(e)

    def mouseMoveEvent(self,e):
        super().mouseMoveEvent(e)
        if e.buttons():
            self.sync()
