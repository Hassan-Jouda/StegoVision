from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF


def navigation_icons(color):
    """Draw at 2× so the workspace rail is crisp at common Windows scale factors."""
    icons = []
    for index in range(8):
        image = QPixmap(48, 48)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(2, 2)
        painter.setPen(QPen(QColor(color), 1.6, Qt.PenStyle.SolidLine,
                            Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))

        def line(points):
            painter.drawPolyline(QPolygonF([QPointF(x, y) for x, y in points]))

        if index == 0:
            for x in (3, 13):
                for y in (3, 13):
                    painter.drawRoundedRect(QRectF(x,y,7,7),1.5,1.5)
        elif index == 1:
            line([(4,15),(15,4),(20,9),(9,20),(3,21),(4,15),(9,20)])
            line([(13,6),(18,11)])
        elif index == 2:
            painter.drawRoundedRect(QRectF(2,5,20,14),2,2)
            line([(3,7),(12,13),(21,7)])
        elif index == 3:
            painter.drawEllipse(QRectF(3,3,12,12))
            line([(14,14),(21,21)])
        elif index == 4:
            painter.drawRoundedRect(QRectF(2,5,8,14),1.5,1.5)
            painter.drawRoundedRect(QRectF(14,5,8,14),1.5,1.5)
        elif index == 5:
            line([(7,2),(7,17),(22,17)])
            line([(2,7),(17,7),(17,22)])
        elif index == 6:
            line([(4,20),(20,20)])
            line([(4,16),(7,12),(10,12),(9,7),(10,4),(14,4),(15,7),(14,12),(17,12),(20,16),(4,16)])
        else:
            for x,y in ((5,8),(12,15),(19,7)):
                line([(x,3),(x,y-2)])
                line([(x,y+2),(x,21)])
                painter.drawEllipse(QPointF(x,y),2,2)
        painter.end()
        image.setDevicePixelRatio(2)
        icons.append(QIcon(image))
    return icons
