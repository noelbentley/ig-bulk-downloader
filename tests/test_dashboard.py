from copy import deepcopy

from PySide6.QtWidgets import QPlainTextEdit

from desktop.models import DownloadOptions
from desktop.services.control import Control
from desktop.services.performance import RunStatistics
from desktop.services.request_trace import RequestTrace, TimedBody
from desktop.storage.local import LocalStore
from desktop.ui.dashboard import Throttle
from desktop.ui.window import MainWindow


def snapshot(seconds, count, **extra):
    return dict(elapsed_seconds=seconds, http_media_pooled_bytes=count,
                http_media_fresh_bytes=0, **extra)


def test_throttle_uses_media_bytes_instead_of_metadata_or_file_counts():
    throttle = Throttle()
    throttle.observe(snapshot(0, 0), True)
    throttle.observe(snapshot(1, 128 * 1024, files=1000, http_body_bytes=100000000), True)
    slow = throttle.target
    throttle.observe(snapshot(2, 128 * 1024 + 8 * 1024 * 1024, files=1000), True)
    assert 0 < slow < throttle.target == 1
    # Coalesced UI refresh and diagnostics callbacks can arrive microseconds apart.
    # They must not replace the recent speed with a zero-length/empty sample.
    throttle.observe(snapshot(2.000001, 128 * 1024 + 8 * 1024 * 1024), True)
    assert throttle.target == 1
    throttle.observe(snapshot(3, 128 * 1024 + 8 * 1024 * 1024, files=2000), True)
    assert throttle.target == 0


def test_throttle_reads_existing_transport_measurements():
    import io
    stats = RunStatistics()
    trace = RequestTrace(stats)
    throttle = Throttle()
    throttle.observe(snapshot(0, 0), True)
    # The same wrapper is used by both the native and optimized pipelines.
    TimedBody(io.BytesIO(b"x" * 4096), trace, "fresh").read()
    TimedBody(io.BytesIO(b"y" * 4096), trace, "pooled").read()
    TimedBody(io.BytesIO(b"metadata" * 10000), trace).read()
    data = stats.snapshot()
    data["elapsed_seconds"] = 1
    throttle.observe(data, True)
    assert throttle.sample == (1, 8192)
    assert throttle.target > 0


def test_throttle_pause_idle_and_new_run_do_not_show_stale_speed():
    throttle = Throttle()
    throttle.observe(snapshot(0, 0), True)
    throttle.observe(snapshot(1, 1024 * 1024), True)
    for _ in range(20):
        throttle.step()
    assert 0 < throttle.fill_width(71) <= 71
    throttle.observe(snapshot(2, 1024 * 1024), False)
    phase = throttle.phase
    throttle.step()
    assert throttle.fill_width(71) == 0 and throttle.phase == phase
    throttle.observe(snapshot(0, 0), True)
    assert throttle.target == 0
    widths = []
    for _ in range(25):
        throttle.step()
        widths.append(throttle.fill_width(71))
    assert 2 <= min(widths) < max(widths) <= 7
    throttle.reset()
    assert throttle.fill_width(71) == 0


def test_dashboard_keeps_download_settings_and_selects_the_same_job_after_clear(app, tmp_path):
    store = LocalStore(tmp_path)
    store.settings["options"].update(profile_picture=False, reels=True)
    store.settings["pipeline"].update(enabled=True, workers=4)
    before = deepcopy({k: store.settings[k] for k in ("options", "pacing", "custom_pacing", "performance", "pipeline")})
    window = MainWindow(store)
    try:
        window.show()
        finished = window.manager.add("finished", str(tmp_path), DownloadOptions())
        keep = window.manager.add("keep", str(tmp_path), DownloadOptions())
        finished.status = "Completed"
        window.refresh()
        window.queue_table.selectRow(1)
        window.clear_finished()
        assert window.selected_job() is keep
        window.save_preferences()
        assert {k: store.settings[k] for k in before} == before
        assert not window.findChildren(QPlainTextEdit)
        assert all(not b.text() and not b.icon().isNull() and b.accessibleName()
                   for b, _ in window.action_buttons)
        app.processEvents()
        # Selection stays visible when keyboard focus moves to a control.
        window.start.setFocus()
        app.processEvents()
        index = window.queue_table.model().index(0, 4)
        image = window.queue_table.viewport().grab().toImage()
        center = window.queue_table.visualRect(index).center()
        assert image.pixelColor(center).name() == "#699793"
    finally:
        window.close()
        store.close()


def test_dashboard_pause_resume_and_completed_profile_clear_throttle(app, tmp_path):
    store = LocalStore(tmp_path)
    window = MainWindow(store)
    try:
        job = window.manager.add("example", str(tmp_path), DownloadOptions())
        window.manager.current = job
        window.manager.running = True
        window.manager.control = Control()
        window.manager.statistics = RunStatistics()
        job.status, job.detail = "Downloading", str(tmp_path / "example" / "file.mp4")
        window.refresh()
        assert window.queue_table.item(0, 3).text() == "Active / Downloading"
        window.update_performance(snapshot(0, 0, active_transfers=1, files_per_minute=1))
        window.update_performance(snapshot(1, 1024 * 1024, active_transfers=1, files_per_minute=1))
        assert window.throttle.target > 0
        window.pause.click()
        assert window.manager.paused and window.pause.accessibleName() == "Resume"
        assert not window.pause.text() and window.throttle.fill_width(71) == 0
        window.pause.click()
        assert not window.manager.paused and window.pause.accessibleName() == "Pause"
        window.manager.current = None
        window.manager.running = False
        job.status = "Completed"
        window.refresh()
        assert not window.throttle_timer.isActive()
        assert window.throttle.fill_width(71) == 0
    finally:
        window.manager.current = None
        window.manager.running = False
        window.close()
        store.close()
