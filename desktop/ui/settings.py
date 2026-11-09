"""Native Qt cards matching the Settings design; no network or scheduling logic."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QFrame, QHBoxLayout, QLabel, QVBoxLayout

from desktop.services.performance import summary_text


class PresetCard(QFrame):
    def __init__(self, profile, description, parent=None):
        super().__init__(parent)
        self.setObjectName("settingsCard")
        self.setFixedHeight(178)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 12, 22, 22)
        layout.setSpacing(6)
        heading = QHBoxLayout()
        heading.setContentsMargins(6, 0, 0, 0)
        title = QLabel("Performance")
        title.setObjectName("settingsHeading")
        heading.addWidget(title)
        self.choice = QCheckBox()
        self.choice.setObjectName("profileChoice")
        self.choice.setAccessibleName(f"Use {profile} performance profile")
        self.choice.setToolTip(f"Use {profile} pacing for the next queue run")
        heading.addWidget(self.choice, 0, Qt.AlignmentFlag.AlignRight)
        layout.addLayout(heading)
        for label, value in (("Performance profile", profile),
                             ("Maximum simultaneous transfers", "1 (supported)")):
            row = QHBoxLayout()
            row.setSpacing(6)
            name = QLabel(label)
            name.setFixedWidth(207)
            row.addWidget(name)
            field = QLabel(value)
            field.setObjectName("settingsValue")
            field.setFixedSize(205, 36)
            row.addWidget(field)
            row.addStretch()
            layout.addLayout(row)
        self.protection = QLabel("Rate-limit protection: Enabled · Restriction cooldown: Automatic")
        layout.addWidget(self.protection)
        layout.addWidget(QLabel(description))


def last_run_text(data):
    if summary_text(data) == "No completed queue run yet.":
        return "No completed queue run yet."
    lines = (
        f"{data['files']} files in {data['elapsed_seconds']:.1f}s · {data['files_per_minute']:.1f} files/min\n"
        f"Failed requests: {data['failed_requests']} · Retries: {data['retry_attempts']}\n"
        f"HTTP requests: {data.get('http_requests', 0)} · {data.get('http_requests_per_file', 0):.2f}/file\n"
        f"Pacing: {data['pacing_seconds']:.1f}s · Rate waits: {data['rate_wait_seconds']:.1f}s\n"
        f"Cooldown: {data['cooldown_seconds']:.1f}s"
    )
    return '<p style="margin:0; line-height:150%">' + lines.replace("\n", "<br>") + "</p>"
