from app.infrastructure.telegram.httpx_telegram import HttpxTelegram


def test_get_updates_allows_long_poll_to_finish(monkeypatch):
    observed = {}

    class Response:
        status_code = 200

        @staticmethod
        def json():
            return {"ok": True, "result": []}

    class Client:
        def __init__(self, timeout):
            observed["timeout"] = timeout

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        @staticmethod
        def post(*args, **kwargs):
            return Response()

    monkeypatch.setattr("app.infrastructure.telegram.httpx_telegram.httpx.Client", Client)

    assert HttpxTelegram("test-token").get_updates(timeout=10) == []
    assert observed["timeout"] == 15
