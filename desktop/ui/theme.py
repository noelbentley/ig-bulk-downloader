import re
from pathlib import Path


DEFAULT_ACCENT = "#cf495b"


def palette(theme="Dark", accent=DEFAULT_ACCENT):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
        accent = DEFAULT_ACCENT
    colors = (dict(bg="#0a1c22", panel="#343947", inset="#1e2129", text="#eef0f6",
                   muted="#a2a9ba", border="#343947", outline="#eef0f6", input="#699793",
                   selection="#699793", track="#d9d9d9") if theme == "Dark" else
              dict(bg="#f0f5f6", panel="#e0e8eb", inset="#ffffff", text="#202f3a",
                   muted="#526873", border="#c2d0d5", outline="#7c919c", input="#c4ddda",
                   selection="#699793", track="#c4cdd2"))
    return dict(colors, accent=accent)


def stylesheet(theme="Dark", accent=DEFAULT_ACCENT):
    c = palette(theme, accent)
    bg, panel, text, muted, border = (c[k] for k in ("bg", "panel", "text", "muted", "border"))
    settings_assets = (Path(__file__).parent / "assets" / "settings").as_posix()
    return f"""
        QWidget {{ color: {text}; font-family: Inter, 'Segoe UI'; font-size: 13px; }}
        QMainWindow, QDialog {{ background: {bg}; }}
        QScrollArea, QWidget#settingsContent, QWidget#settingsViewport {{ background: {bg}; border: 0; }}
        QSpinBox:disabled {{ color: {muted}; }}
        QLabel#title {{ font-size: 28px; font-weight: 700; }}
        QLabel#subtitle, QLabel#muted {{ color: {muted}; }}
        QLabel#metric {{ font-size: 16px; font-weight: 600; padding: 14px 20px;
                          background: {c['input']}; border: 1px solid {border}; border-radius: 10px; }}
        QLabel#queueStatus {{ color: {c['accent']}; padding: 3px 6px 0; }}
        QGroupBox {{ background: {panel}; border: 1px solid {border}; border-radius: 10px;
                     margin-top: 15px; padding: 18px 12px 12px; font-weight: 600; }}
        QGroupBox::title {{ subcontrol-origin: margin; left: 14px; padding: 0 6px; }}
        QLineEdit, QComboBox, QSpinBox {{ background: {c['input']}; color: {text};
            border: 1px solid {border}; border-radius: 6px; padding: 8px;
            selection-background-color: {c['accent']}; selection-color: white; }}
        QLineEdit {{ placeholder-text-color: {text}; }}
        QComboBox QAbstractItemView {{ background: {panel}; color: {text};
            selection-background-color: {c['selection']}; selection-color: white; }}
        QPlainTextEdit, QTableWidget {{ background: {panel}; border: 1px solid {border};
            border-radius: 6px; padding: 8px; selection-background-color: {c['selection']}; selection-color: white; }}
        QPushButton {{ background: {c['inset']}; border: 1px solid {border}; border-radius: 6px; padding: 9px 15px; }}
        QPushButton:hover {{ border-color: {c['accent']}; }}
        QPushButton#primary, QPushButton#coral {{ background: {c['accent']}; color: white;
            border-color: {c['accent']}; }}
        QPushButton#primary {{ font-weight: 600; border-color: {c['outline']}; }}
        QPushButton:disabled {{ color: {muted}; background: {bg}; border-color: {border}; }}
        QPushButton[iconOnly="true"] {{ padding: 0; }}
        QTabWidget::pane {{ border: 0; }}
        QTabBar::tab {{ padding: 12px 22px; color: {muted}; border-bottom: 2px solid transparent; }}
        QTabBar::tab:selected {{ color: {text}; border-bottom: 2px solid {c['accent']}; }}
        QHeaderView::section {{ background: {panel}; color: {muted}; border: 0;
                                padding: 10px 5px; }}
        QTableWidget {{ gridline-color: {border}; }}
        QTableWidget::item:selected {{ background: {c['selection']}; color: white; }}
        QTableWidget#downloadQueue {{ border: 0; border-radius: 8px; padding: 8px; outline: 0; }}
        QTableWidget#downloadQueue::item {{ border: 0; padding: 0; background: transparent; }}
        QTableWidget#downloadQueue::item:selected {{ background: transparent; }}
        QFrame#dashboardOutline {{ border: 1px solid {c['outline']}; border-radius: 8px; }}
        QFrame#dashboardCard {{ background: {panel}; border: 0; border-radius: 8px; }}
        QFrame#performanceInfo {{ background: {c['inset']}; border: 0; border-radius: 6px; }}
        QFrame#settingsCard {{ background: {panel}; border: 0; border-radius: 8px; }}
        QLabel#settingsHeading {{ font-weight: 600; }}
        QLabel#settingsValue {{ background: {c['input']}; border: 1px solid {border};
            border-radius: 6px; padding-left: 9px; }}
        QLabel#experimentalBehavior {{ font-size: 16px; }}
        QFrame#experimentalDivider {{ background: {c['accent']}; border: 0; }}
        QCheckBox#profileChoice {{ padding: 0; spacing: 0; }}
        QCheckBox#profileChoice::indicator {{ width: 11px; height: 11px;
            border: 1px solid {c['outline']}; background: {c['inset']}; }}
        QCheckBox#profileChoice::indicator:checked {{ background: {c['accent']}; }}
        QCheckBox#experimentalChoice::indicator {{ width: 14px; height: 14px;
            border: 1px solid {c['outline']}; border-radius: 4px; background: {c['inset']}; }}
        QCheckBox#experimentalChoice::indicator:checked {{ background: {c['accent']}; }}
        QSpinBox#optimizedTransfers {{ padding-left: 17px; padding-right: 30px; }}
        QSpinBox#optimizedTransfers::up-button {{ subcontrol-origin: border;
            subcontrol-position: center right; right: 16px; width: 12px; height: 12px; border: 0; }}
        QSpinBox#optimizedTransfers::down-button {{ subcontrol-origin: border;
            subcontrol-position: center right; right: 3px; width: 12px; height: 12px; border: 0; }}
        QSpinBox#optimizedTransfers::up-arrow {{ image: url("{settings_assets}/increase.svg"); width: 12px; height: 12px; }}
        QSpinBox#optimizedTransfers::down-arrow {{ image: url("{settings_assets}/chevron.svg"); width: 12px; height: 12px; }}
        QProgressBar {{ border: 0; background: {panel}; border-radius: 4px; height: 16px; text-align: center; }}
        QProgressBar::chunk {{ background: {c['accent']}; border-radius: 3px; }}
        QProgressBar#profileProgress {{ min-height: 24px; max-height: 24px; }}
        QCheckBox {{ padding: 5px; }}
        QStatusBar {{ color: {c['accent']}; background: {bg}; }}
    """
