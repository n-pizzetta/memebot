"""RugCheck errors are journaled with their cause, and the token is still rejected."""
import requests

from bot import clients, logic


def test_rugcheck_gate_keeps_failing_closed_and_names_the_cause():
    assert logic.rugcheck_gate(None) == "rugcheck_unavailable"
    assert logic.rugcheck_gate(None, "429") == "rugcheck_unavailable:429"
    assert logic.rugcheck_gate(None, "502") == "rugcheck_unavailable:502"
    assert logic.rugcheck_gate({}) == "rugcheck_unavailable:empty"
    assert logic.rugcheck_gate([1]) == "rugcheck_unavailable:invalid"
    # Every unavailable case is a rejection (a non-None verdict).
    for args in [(None,), (None, "Timeout"), ({},), ([],), ("x",)]:
        assert logic.rugcheck_gate(*args) is not None
    # A clean report still passes, a danger still rejects.
    assert logic.rugcheck_gate({"risks": []}, None) is None
    assert logic.rugcheck_gate({"risks": [{"name": "X", "level": "danger"}]}) == "rugcheck_danger:X"


def test_rugcheck_report_returns_the_error_cause(monkeypatch):
    def http_502(url, params=None, tries=3):
        resp = requests.Response()
        resp.status_code = 502
        raise requests.HTTPError("bad gateway", response=resp)

    def rate_limited(url, params=None, tries=3):
        raise RuntimeError(f"rate limited: {url}")

    def timeout(url, params=None, tries=3):
        raise requests.Timeout("slow")

    def ok(url, params=None, tries=3):
        return {"risks": []}

    for fake, expected in [(http_502, (None, "502")), (rate_limited, (None, "429")),
                           (timeout, (None, "Timeout")), (ok, ({"risks": []}, None))]:
        monkeypatch.setattr(clients, "_get", fake)
        assert clients.rugcheck_report("mint") == expected
    monkeypatch.setattr(clients, "_get", http_502)
    assert clients.rugcheck_summary("mint") is None
