"""Compact queue presentation; download scheduling stays in QueueManager."""
import math
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPalette, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QStyle, QStyledItemDelegate, QStyleOptionViewItem


ASSETS = Path(__file__).parent / "assets"


@lru_cache(maxsize=64)
def action_icon(name, color, disabled):
    """Render the exported Figma vector at its native size in a 20 px slot."""
    renderer = QSvgRenderer(str(ASSETS / (name + ".svg")))
    if not renderer.isValid():
        raise ValueError(f"Missing dashboard icon: {name}")
    icon = QIcon()
    size = renderer.viewBoxF().size()
    for mode, tint in ((QIcon.Mode.Normal, color), (QIcon.Mode.Disabled, disabled)):
        pixmap = QPixmap(40, 40)
        pixmap.setDevicePixelRatio(2)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        renderer.render(painter, QRectF((20 - size.width()) / 2, (20 - size.height()) / 2,
                                       size.width(), size.height()))
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
        painter.fillRect(QRectF(0, 0, 20, 20), QColor(tint))
        painter.end()
        icon.addPixmap(pixmap, mode)
    return icon


class Throttle:
    """Recent media byte throughput, independent of the number/size of files.

    Full scale is 8 MiB/s; the logarithmic curve keeps slower transfers legible.
    Only cumulative numeric diagnostics enter this model, never URLs or files.
    """
    def __init__(self):
        self.reset()

    def reset(self):
        self.sample = None
        self.target = self.level = self.phase = 0.0
        self.working = False

    def observe(self, data, working):
        elapsed = float(data.get("elapsed_seconds", 0))
        count = data.get("http_media_fresh_bytes", 0) + data.get("http_media_pooled_bytes", 0)
        previous = self.sample
        self.working = working
        if previous is None or elapsed < previous[0] or count < previous[1]:
            self.target = 0.0
            self.sample = elapsed, count
        elif elapsed - previous[0] >= 0.2:
            rate = max(0, (count - previous[1]) / (elapsed - previous[0]))
            self.target = min(1.0, math.log1p(rate / (128 * 1024)) / math.log1p(64))
            self.sample = elapsed, count
        if not working:
            self.target = self.level = 0.0
            self.sample = elapsed, count

    def step(self):
        self.level += (self.target - self.level) * 0.16
        if self.working:
            self.phase = (self.phase + 0.04) % 1.0

    def fill_width(self, width):
        if not self.working:
            return 0.0
        # A five-pixel nudge forward, three back, then a soft return.
        if self.phase < 0.4:
            pulse = 5 * self.phase / 0.4
        elif self.phase < 0.75:
            pulse = 5 - 3 * (self.phase - 0.4) / 0.35
        else:
            pulse = 2 * (1 - self.phase) / 0.25
        return min(width, max(2.0, self.level * width) + pulse)


def activity_text(job):
    """Show meaningful states in the queue instead of scrolling filenames."""
    if job.status == "Queued":
        return "Ready"
    if job.status == "Completed":
        return "Files in folder"
    if job.status == "Downloading":
        if job.detail.startswith("Respecting Instagram rate limit;"):
            return job.detail
        if "Looking up @" in job.detail or job.detail.startswith("Optimized public feed:"):
            return "Scanning account"
        return "Active / Downloading"
    if job.status == "Awaiting authentication":
        return "Waiting for sign-in"
    if job.status == "Pausing":
        return "Finishing current transfer"
    if job.status == "Paused":
        return "Paused"
    if job.status in ("Batch pause", "Long rest", "Restriction cooldown"):
        return job.detail or job.status
    return job.detail or job.status


class QueueDelegate(QStyledItemDelegate):
    def __init__(self, window):
        super().__init__(window.queue_table)
        self.window = window

    def paint(self, painter, option, index):
        painter.save()
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        if selected:
            row_rect = QRectF(0, option.rect.top() + 3,
                              self.window.queue_table.viewport().width(), option.rect.height() - 6)
            path = QPainterPath()
            path.addRoundedRect(row_rect, 8, 8)
            painter.setClipRect(option.rect)
            painter.fillPath(path, QColor(self.window.colors["selection"]))
        if index.column() == 4:
            job = self.window.manager.current
            active = job is not None and index.siblingAtColumn(0).data(Qt.ItemDataRole.UserRole) == job.id
            if active:
                track = QRectF(option.rect.center().x() - 35.5, option.rect.center().y() - 6.5, 71, 13)
                painter.fillRect(track, QColor(self.window.colors["track"]))
                fill = QRectF(track)
                fill.setWidth(self.window.throttle.fill_width(track.width()))
                painter.fillRect(fill, QColor(self.window.colors["accent"]))
        else:
            item = QStyleOptionViewItem(option)
            item.state &= ~(QStyle.StateFlag.State_Selected | QStyle.StateFlag.State_HasFocus)
            item.backgroundBrush = Qt.BrushStyle.NoBrush
            item.rect.adjust(5, 0, -5, 0)
            if selected:
                item.palette.setColor(QPalette.ColorRole.Text, QColor("#ffffff"))
            super().paint(painter, item, index)
        painter.restore()
