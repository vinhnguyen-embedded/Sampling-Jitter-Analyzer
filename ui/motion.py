"""Native interaction feedback adapted from Prototype C.
Unslop design guidance by Damir Sokolovsky, CC BY 4.0.
"""
from PySide6.QtCore import QEasingCurve, QPointF, QPropertyAnimation, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import QCheckBox, QComboBox, QGraphicsOpacityEffect, QPushButton, QTabBar, QTabWidget

from ui.theme import TEXT as INK


def motion(parent, setter, duration=150):
    animation = QVariantAnimation(parent)
    animation.setDuration(duration)
    animation.setEasingCurve(QEasingCurve.Type.OutCubic)
    animation.valueChanged.connect(setter)
    return animation


def animate(animation, start, end):
    animation.stop()
    animation.setStartValue(start)
    animation.setEndValue(end)
    animation.start()


class Action(QPushButton):
    def __init__(self, text, command, primary=False):
        super().__init__(text)
        self.clicked.connect(command)
        self.primary = primary
        self.hover = self.press = self.ripple = 0.
        self.origin = QPointF()
        self.hover_animation = motion(self, lambda value: self.set_level("hover", value), 115)
        self.press_animation = motion(self, lambda value: self.set_level("press", value), 85)
        self.ripple_animation = motion(self, lambda value: self.set_level("ripple", value), 285)
        self.setMinimumHeight(36)
        self.setStyleSheet("padding: 0 12px;")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.pressed.connect(self.impulse)
        self.released.connect(lambda: animate(self.press_animation, self.press, 0.))

    def set_level(self, name, value):
        setattr(self, name, value)
        self.update()

    def enterEvent(self, event):
        animate(self.hover_animation, self.hover, 1.)
        super().enterEvent(event)

    def leaveEvent(self, event):
        animate(self.hover_animation, self.hover, 0.)
        super().leaveEvent(event)

    def impulse(self):
        animate(self.press_animation, self.press, 1.)
        if self.primary:
            if not self.underMouse():
                self.origin = QPointF(self.rect().center())
            animate(self.ripple_animation, .001, 1.)

    def mousePressEvent(self, event):
        self.origin = event.position()
        super().mousePressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(.75, .75 + self.press, -.75, -.75)
        shape = QPainterPath()
        shape.addRoundedRect(rect, 7, 7)
        level = round((235 + 13*self.hover - 18*self.press) if self.primary
                      else (47 + 10*self.hover - 5*self.press))
        nav = bool(self.property("nav"))
        if not self.isEnabled():
            level = 40
        if not nav or self.isChecked() or self.hover > .01:
            painter.fillPath(shape, QColor(level, level, level-2 if self.primary else level))
        painter.setPen(QColor("#d9ceba" if self.hasFocus() else "#525252" if not self.primary else "#dedbd3"))
        if not nav or self.hasFocus():
            painter.drawPath(shape)
        if self.primary and 0 < self.ripple < 1:
            painter.save()
            painter.setClipPath(shape)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(40, 36, 28, int(36*(1-self.ripple))))
            radius = self.ripple * (self.width() + self.height())
            painter.drawEllipse(self.origin, radius, radius)
            painter.restore()
        painter.setPen(QColor("#999999" if not self.isEnabled() else "#252525" if self.primary else INK))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.text())


class Tabs(QTabBar):
    def __init__(self):
        super().__init__()
        self.indicator = QRectF()
        self.slide = motion(self, self.set_indicator, 175)
        self.currentChanged.connect(self.move_indicator)

    def set_indicator(self, rect):
        self.indicator = rect
        self.update()

    def target(self):
        rect = self.tabRect(self.currentIndex())
        return QRectF(rect.left()+12, rect.bottom()-1, max(0, rect.width()-24), 2)

    def move_indicator(self, _):
        end = self.target()
        animate(self.slide, self.indicator if not self.indicator.isEmpty() else end, end)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.slide.stop()
        self.set_indicator(self.target())

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.fillRect(self.indicator, QColor("#e8dac0"))


class Presets(QComboBox):
    def showPopup(self):
        super().showPopup()
        popup = self.view().window()
        if popup is self.window():
            return
        self.fade = QPropertyAnimation(popup, b"windowOpacity", self)
        self.fade.setDuration(135)
        self.fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.fade.setStartValue(.35)
        self.fade.setEndValue(1.)
        self.fade.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)


class CursorSwitch(QCheckBox):
    def __init__(self):
        super().__init__("Con trỏ mẫu")
        self.setChecked(True)
        self.position = 1.
        self.slide = motion(self, self.set_position, 140)
        self.toggled.connect(lambda value: animate(self.slide, self.position, float(value)))
        self.setMinimumWidth(128)
        self.setFixedHeight(32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_position(self, value):
        self.position = value
        self.update()

    def hitButton(self, position):
        return self.rect().contains(position)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QColor("#d9ceba" if self.hasFocus() else "#565656"))
        painter.setBrush(QColor("#414141"))
        painter.drawRoundedRect(QRectF(1, 7, 32, 17), 8, 8)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#f0e7d4" if self.isChecked() else "#a5a5a5"))
        painter.drawEllipse(QRectF(4 + 14*self.position, 10, 11, 11))
        painter.setPen(QColor(INK))
        painter.drawText(QRectF(42, 0, self.width()-42, self.height()), Qt.AlignmentFlag.AlignVCenter, self.text())


class AnimatedTabs(QTabWidget):
    def __init__(self):
        super().__init__()
        self.setTabBar(Tabs())


def pulse(widget, start=.78, duration=140):
    """Reveal already-present content without altering values or geometry."""
    if not widget.isVisible():
        return
    if not hasattr(widget, "_pulse"):
        effect = QGraphicsOpacityEffect(widget, opacity=1.)
        widget.setGraphicsEffect(effect)
        animation = QPropertyAnimation(effect, b"opacity", widget)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        widget._pulse = animation
    widget._pulse.setDuration(duration)
    animate(widget._pulse, start, 1.)
