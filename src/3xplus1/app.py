"""PySide6 UI to visualise the Collatz (3x+1) sequence with animation."""

from __future__ import annotations

import math
from typing import List

from PySide6 import QtCore, QtGui, QtWidgets


def collatz_next(value: int) -> int:
    return value // 2 if value % 2 == 0 else 3 * value + 1


class CollatzView(QtWidgets.QGraphicsView):
    """Scene that draws the sequence and supports zoom/pan."""

    _MARGIN = 24

    def __init__(self) -> None:
        super().__init__()
        self.setScene(QtWidgets.QGraphicsScene(self))
        self.setRenderHint(QtGui.QPainter.Antialiasing)
        self.setBackgroundBrush(QtGui.QColor("#0f172a"))
        self.setTransformationAnchor(QtWidgets.QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QtWidgets.QGraphicsView.AnchorUnderMouse)
        self._panning = False
        self._pan_start = QtCore.QPoint()
        self._zoom_factor = 1.0
        self._show_numbers = True
        self._use_log_scale = False

    def wheelEvent(self, event: QtGui.QWheelEvent) -> None:  # noqa: N802
        delta = event.angleDelta().y()
        if delta == 0:
            return
        factor = 1.1 if delta > 0 else 1 / 1.1
        self._zoom_factor = max(0.3, min(8.0, self._zoom_factor * factor))
        self.scale(factor, factor)

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
        if event.button() == QtCore.Qt.LeftButton:
            self._panning = True
            self._pan_start = event.pos()
            self.setCursor(QtCore.Qt.ClosedHandCursor)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
        if self._panning:
            delta = event.pos() - self._pan_start
            self._pan_start = event.pos()
            self.translate(delta.x(), delta.y())
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
        if event.button() == QtCore.Qt.LeftButton:
            self._panning = False
            self.setCursor(QtCore.Qt.ArrowCursor)
        super().mouseReleaseEvent(event)

    def reset_view(self) -> None:
        self.resetTransform()
        self._zoom_factor = 1.0

    def set_show_numbers(self, enabled: bool) -> None:
        self._show_numbers = enabled

    def set_log_scale(self, enabled: bool) -> None:
        self._use_log_scale = enabled

    def draw_sequence(self, sequence: List[int]) -> None:
        scene = self.scene()
        if scene is None:
            return

        scene.clear()
        margin = self._MARGIN

        if not sequence:
            scene.addText("Gib eine positive Zahl ein und drücke Enter.")
            return

        view_size = self.viewport().size()
        width = max(300, view_size.width())
        height = max(240, view_size.height())

        raw_max_val = max(sequence)
        if self._use_log_scale:
            y_values = [math.log10(value) if value > 0 else 0 for value in sequence]
        else:
            y_values = sequence

        max_val = max(y_values)
        usable_height = max(1, height - 2 * margin)
        y_scale = usable_height / max(max_val, 1e-9)

        num_points = len(sequence)
        x_span = max(1, width - 2 * margin)
        x_step = x_span / max(1, num_points - 1)

        points: list[QtCore.QPointF] = []
        for i, value in enumerate(y_values):
            x = margin + i * x_step if num_points > 1 else width / 2
            y = height - margin - value * y_scale
            points.append(QtCore.QPointF(x, y))

        scene.setSceneRect(0, 0, width, height)

        pen_axis = QtGui.QPen(QtGui.QColor("#1f2937"), 2)
        scene.addLine(
            margin, height - margin, width - margin, height - margin, pen_axis
        )
        scene.addLine(margin, margin, margin, height - margin, pen_axis)

        grid_pen = QtGui.QPen(QtGui.QColor("#111827"))
        grid_pen.setStyle(QtCore.Qt.DashLine)
        for i in range(5):
            y = margin + i * (usable_height / 4)
            scene.addLine(margin, y, width - margin, y, grid_pen)

        if len(points) >= 2:
            path = QtGui.QPainterPath(points[0])
            for point in points[1:]:
                path.lineTo(point)
            line_pen = QtGui.QPen(QtGui.QColor("#7dd3fc"), 3)
            line_pen.setCosmetic(True)
            scene.addPath(path, line_pen)

        for point, value in zip(points, sequence):
            scene.addEllipse(
                point.x() - 3,
                point.y() - 3,
                6,
                6,
                QtGui.QPen(QtCore.Qt.NoPen),
                QtGui.QBrush(QtGui.QColor("#0ea5e9")),
            )
            if self._show_numbers:
                text_item = scene.addText(str(value), QtGui.QFont("Helvetica", 9))
                text_item.setDefaultTextColor(QtGui.QColor("#e2e8f0"))
                text_item.setPos(
                    point.x() - text_item.boundingRect().width() / 2, point.y() - 18
                )

        if points:
            start_pen = QtGui.QPen(QtGui.QColor("#0ea5e9"), 3)
            start_pen.setCosmetic(True)
            end_pen = QtGui.QPen(QtGui.QColor("#22c55e"), 3)
            end_pen.setCosmetic(True)
            scene.addEllipse(points[0].x() - 6, points[0].y() - 6, 12, 12, start_pen)
            scene.addEllipse(points[-1].x() - 6, points[-1].y() - 6, 12, 12, end_pen)

        max_text = scene.addText(
            f"Max: {raw_max_val}", QtGui.QFont("Helvetica", 11, QtGui.QFont.Bold)
        )
        max_text.setDefaultTextColor(QtGui.QColor("#94a3b8"))
        max_text.setPos(width - margin - max_text.boundingRect().width(), margin)


class CollatzWindow(QtWidgets.QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Collatz Visualiser (PySide6)")
        self.resize(900, 600)

        self.sequence: List[int] = []
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self._tick)

        container = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(container)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        input_row = QtWidgets.QHBoxLayout()
        input_row.addWidget(QtWidgets.QLabel("Gib eine Zahl ein:"))

        self.input_edit = QtWidgets.QLineEdit("11")
        self.input_edit.setFixedWidth(120)
        self.input_edit.returnPressed.connect(self._on_calculate)
        input_row.addWidget(self.input_edit)

        self.start_button = QtWidgets.QPushButton("Visualisieren")
        self.start_button.clicked.connect(self._on_calculate)
        input_row.addWidget(self.start_button)

        input_row.addStretch()

        self.status_label = QtWidgets.QLabel("Warte auf eine Zahl …")
        input_row.addWidget(self.status_label)
        layout.addLayout(input_row)

        delay_row = QtWidgets.QHBoxLayout()
        delay_row.addWidget(QtWidgets.QLabel("Pause zwischen Schritten:"))
        self.delay_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.delay_slider.setRange(0, 1000)
        self.delay_slider.setValue(50)
        self.delay_slider.valueChanged.connect(self._on_delay_change)
        delay_row.addWidget(self.delay_slider, stretch=1)
        self.delay_value = QtWidgets.QLabel("25 ms")
        delay_row.addWidget(self.delay_value)
        self.show_numbers_checkbox = QtWidgets.QCheckBox("Nummern anzeigen")
        self.show_numbers_checkbox.setChecked(True)
        self.show_numbers_checkbox.toggled.connect(self._on_show_numbers_toggle)
        delay_row.addWidget(self.show_numbers_checkbox)
        self.log_scale_checkbox = QtWidgets.QCheckBox("Y-Achse log")
        self.log_scale_checkbox.setChecked(False)
        self.log_scale_checkbox.toggled.connect(self._on_log_scale_toggle)
        delay_row.addWidget(self.log_scale_checkbox)
        layout.addLayout(delay_row)

        self.view = CollatzView()
        layout.addWidget(self.view, stretch=1)

        self.setCentralWidget(container)

    def _on_delay_change(self, value: int) -> None:
        self.delay_value.setText(f"{value} ms")
        if self.timer.isActive():
            self.timer.setInterval(max(0, value))

    def _on_calculate(self) -> None:
        text = self.input_edit.text().strip()
        try:
            start = int(text)
        except ValueError:
            self.status_label.setText("Bitte eine gültige ganze Zahl eingeben.")
            return

        if start <= 0:
            self.status_label.setText("Die Zahl muss positiv sein.")
            return

        self.timer.stop()
        self.sequence = [start]
        self.view.reset_view()
        self.view.draw_sequence(self.sequence)
        self._update_status()
        self.timer.start(max(0, self.delay_slider.value()))

    def _update_status(self) -> None:
        steps = len(self.sequence) - 1
        current = self.sequence[-1]
        peak = max(self.sequence)
        self.status_label.setText(
            f"Schritt: {steps} | Aktuell: {current} | Maximum: {peak} | Länge: {len(self.sequence)}"
        )

    def _on_show_numbers_toggle(self, checked: bool) -> None:
        self.view.set_show_numbers(checked)
        if self.sequence:
            self.view.draw_sequence(self.sequence)

    def _on_log_scale_toggle(self, checked: bool) -> None:
        self.view.set_log_scale(checked)
        if self.sequence:
            self.view.draw_sequence(self.sequence)

    def _tick(self) -> None:
        if not self.sequence:
            self.timer.stop()
            return

        current = self.sequence[-1]
        if current == 1:
            self.timer.stop()
            self.status_label.setText(
                f"Fertig. Schritte: {len(self.sequence) - 1} | Maximum: {max(self.sequence)} | Länge: {len(self.sequence)}"
            )
            return

        self.sequence.append(collatz_next(current))
        self.view.draw_sequence(self.sequence)
        self._update_status()


def main() -> None:
    app = QtWidgets.QApplication([])
    window = CollatzWindow()
    window.show()
    app.exec()


if __name__ == "__main__":
    main()
