from dataclasses import asdict
import json

import pytest

from desktop.services.performance import RunStatistics, preset_pacing
from desktop.storage.local import LocalStore
from desktop.ui.window import MainWindow


@pytest.mark.parametrize("enabled,expected", [(True, "Conservative"), (False, "Balanced")])
def test_legacy_custom_settings_migrate_to_a_documented_preset(tmp_path, enabled, expected):
    store = LocalStore(tmp_path)
    store.settings["performance"]["profile"] = "Custom"
    store.settings["pacing"].update(enabled=enabled, batch_min=11, batch_max=12)
    store.settings["destination"] = str(tmp_path / "archive")
    store.settings["pipeline"].update(enabled=True, workers=5)
    store.save_settings()
    store.close()
    migrated = LocalStore(tmp_path)
    assert migrated.settings["performance"]["profile"] == expected
    assert migrated.settings["pacing"] == asdict(preset_pacing(expected))
    assert migrated.settings["destination"] == str(tmp_path / "archive")
    assert migrated.settings["pipeline"] == {"enabled": True, "workers": 5}
    migrated.close()


def test_running_queue_locks_presets_and_experimental_controls(app, tmp_path):
    store = LocalStore(tmp_path)
    window = MainWindow(store)
    try:
        window.manager.running = True
        window.refresh()
        assert all(not choice.isEnabled() for choice in window.profile_choices.values())
        assert not window.optimized_enabled.isEnabled()
        window.manager.running = False
        window.refresh()
        assert all(choice.isEnabled() for choice in window.profile_choices.values())
        assert not window.optimized_workers.isEnabled()
        window.optimized_enabled.click()
        assert window.optimized_workers.isEnabled()
        assert (window.optimized_workers.minimum(), window.optimized_workers.maximum()) == (1, 5)
    finally:
        window.manager.running = False
        window.close()
        store.close()


def test_last_run_card_uses_actual_data_and_exports_full_diagnostics(app, tmp_path, monkeypatch):
    import desktop.ui.window as ui
    store = LocalStore(tmp_path)
    window = MainWindow(store)
    try:
        assert window.last_performance.text() == "No completed queue run yet."
        data = RunStatistics().finish()
        data.update(files=64, elapsed_seconds=120, files_per_minute=32,
                    http_requests=80, http_requests_per_file=1.25, password="must-not-export")
        store.settings["last_performance"] = data
        window.finish_performance(data)
        assert "64 files in 120.0s" in window.last_performance.text()
        assert "328 files" not in window.last_performance.text()
        assert window.export_report.objectName() == "coral"
        target = tmp_path / "export.json"
        monkeypatch.setattr(ui.QFileDialog, "getSaveFileName", lambda *args: (str(target), ""))
        window.export_report.click()
        report = json.loads(target.read_text())
        assert report["files"] == 64 and report["http_requests"] == 80
        assert "discovery_seconds" in report and "password" not in report
    finally:
        window.close()
        store.close()
