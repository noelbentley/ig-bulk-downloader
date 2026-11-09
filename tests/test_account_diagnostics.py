import json
from types import SimpleNamespace

import instaloader
import pytest

from desktop.services.account_diagnostics import account_failure
from desktop.services.errors import classify_error
from desktop.workers.tasks import AccountWorker


@pytest.mark.parametrize("error,kind", [
    (instaloader.LoginException('Login error: "fail" status, message "feedback_required".'), "restricted"),
    (instaloader.LoginException("Login: Checkpoint required. Point your browser to https://example.com/secret"), "restricted"),
    (instaloader.LoginException("Login error: JSON decode fail, 403 - Forbidden."), "restricted"),
    (instaloader.LoginException("Login error: JSON decode fail, 200 - OK."), "login_response"),
    (instaloader.LoginException("Login error: User example does not exist."), "credentials"),
    (instaloader.BadCredentialsException("Wrong password"), "credentials"),
])
def test_login_error_categories(error, kind):
    assert classify_error(error).kind == kind


def test_diagnostic_only_keeps_allowlisted_fields():
    try:
        raise instaloader.ConnectionException(
            'HTTP 429 feedback_required https://example.com/secret sessionid=secret password=secret')
    except Exception as cause:
        error = instaloader.LoginException("Could not sign in: private-server-message")
        error.__cause__ = cause
    diagnostic = account_failure(error, "verify_session")
    assert diagnostic["exception_types"] == ["LoginException", "ConnectionException"]
    assert diagnostic["http_statuses"] == [429]
    assert diagnostic["reasons"] == ["feedback_required"]
    assert diagnostic["kind"] == "rate_limit"
    rendered = json.dumps(diagnostic)
    for secret in ("secret", "example.com", "private-server-message", "sessionid", "password="):
        assert secret not in rendered


def test_diagnostic_does_not_treat_secret_numbers_as_http_statuses():
    diagnostic = account_failure(instaloader.LoginException(
        "Unexpected response password=429 sessionid=401 https://example.com/500"), "sign_in")
    assert diagnostic["http_statuses"] == []


def test_diagnostic_retains_http_200_invalid_json():
    diagnostic = account_failure(instaloader.LoginException(
        "Login error: JSON decode fail, 200 - OK."), "sign_in")
    assert diagnostic["http_statuses"] == [200]


def test_worker_retains_verification_failure_without_saving_session(tmp_path):
    class Loader:
        def __init__(self, **kwargs):
            self.context = SimpleNamespace()
        def login(self, username, password):
            pass
        def test_login(self):
            raise KeyError("private-server-field")
        def save_session(self):
            pytest.fail("Unverified sessions must not be saved")
        def close(self):
            self.closed = True

    sessions = SimpleNamespace(root=tmp_path / "sessions")
    worker = AccountWorker(sessions, "example", "secret-password", loader_factory=Loader)
    worker.run()
    assert not worker.success
    assert worker.password is worker.code is None
    assert "verify_session; KeyError" in worker.message
    saved = json.loads((tmp_path / "diagnostics" / "last-account.json").read_text())
    assert saved["reasons"] == ["missing_response_field"]
    assert "secret-password" not in json.dumps(saved)
    assert "private-server-field" not in json.dumps(saved)


def test_worker_accepts_case_insensitive_instagram_username():
    saved = []
    class Loader:
        def __init__(self, **kwargs):
            self.context = SimpleNamespace()
        def login(self, username, password):
            pass
        def test_login(self):
            return "Example"
        def save_session(self):
            return {"sessionid": "test-cookie"}
        def close(self):
            pass
    worker = AccountWorker(SimpleNamespace(save=lambda *args: saved.append(args)),
                           "example", "test-password", loader_factory=Loader)
    worker.run()
    assert worker.success and saved == [("example", {"sessionid": "test-cookie"})]
