"""Reloading the page mid-reply: the browser drops the AG-UI stream, but the reply runs on and
is saved, and the Session's view says a reply is still running until then.

The in-process TestClient reads the whole response, so it can't hang up mid-stream: these tests
run the app on a real server and close the connection like a reloaded page does."""
import json
import socket
import sys
import threading
import time
from pathlib import Path

import httpx
import uvicorn

sys.path.insert(0, str(Path(__file__).parent))
from stub_llm import StubLLM, tool_call  # noqa: E402
from test_session_chat import project  # noqa: E402
from test_stop import blocking  # noqa: E402

WAIT = 10


def serve(app):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    threading.Thread(target=server.run, daemon=True).start()
    deadline = time.monotonic() + WAIT
    while not server.started:
        assert time.monotonic() < deadline, "the server never started"
        time.sleep(0.02)
    return server, f"http://127.0.0.1:{port}"


def body(sid, text):
    return {"threadId": sid, "runId": "r1", "state": {}, "messages": [{"id": "m1", "role": "user", "content": text}],
            "tools": [], "context": [], "forwardedProps": {}}


def reload_mid_reply(url, sid, text, entered):
    """Send a message as the page does, wait until the reply is running, then drop the
    connection the way a reloaded page does."""
    host, port = url.removeprefix("http://").split(":")
    payload = json.dumps(body(sid, text)).encode()
    with socket.create_connection((host, int(port)), timeout=WAIT) as sock:
        sock.sendall(b"POST /api/agent HTTP/1.1\r\nHost: app\r\nAccept: text/event-stream\r\n"
                     b"Content-Type: application/json\r\nContent-Length: %d\r\n\r\n" % len(payload) + payload)
        assert sock.recv(4096).startswith(b"HTTP/1.1 200")
        assert entered.wait(WAIT), "the reply never reached the Lead's call"


def until(fn, what):
    deadline = time.monotonic() + WAIT
    while not (v := fn()):
        assert time.monotonic() < deadline, what
        time.sleep(0.05)
    return v


def test_reply_survives_a_page_reload(projects_root, make_client):
    project(projects_root)
    entered, release = threading.Event(), threading.Event()
    lead = StubLLM(responder=blocking(entered, release, "The reply, finished after the reload."))
    server, url = serve(make_client(llms={"Lead": lead}).app)
    try:
        sid = httpx.post(f"{url}/api/projects/widget/sessions").json()["id"]
        reload_mid_reply(url, sid, "Blink faster", entered)
        # The page has reloaded: reopening the Session shows the reply still running.
        view = httpx.get(f"{url}/api/sessions/{sid}").json()
        assert view["replying"]["content"] == "Blink faster" and view["replying"]["attachments"] == []
        assert view["replying"]["text"] == ""  # nothing streamed yet
        assert view["messages"] == []
        release.set()
        view = until(lambda: (v := httpx.get(f"{url}/api/sessions/{sid}").json())["replying"] is None and v,
                     "the reply never finished after the reload")
        assert [(m["role"], m["content"]) for m in view["messages"]] == [
            ("user", "Blink faster"), ("assistant", "The reply, finished after the reload.")]
        # The Session is free again for the next message.
        r = httpx.post(f"{url}/api/agent", json=body(sid, "Thanks"), headers={"accept": "text/event-stream"},
                       timeout=WAIT)
        assert r.status_code == 200
    finally:
        release.set()
        server.should_exit = True


def test_reopening_mid_reply_shows_the_running_assignment(projects_root, make_client):
    project(projects_root)
    entered, release = threading.Event(), threading.Event()
    lead = StubLLM(responses=[tool_call("delegate_to_specialist", {"specialist": "firmware", "task": "Blink faster"}),
                              "Firmware made it blink faster."])
    firmware = StubLLM(responder=blocking(entered, release, "Changed the delay to 250 ms."))
    server, url = serve(make_client(llms={"Lead": lead, "Firmware": firmware}).app)
    try:
        sid = httpx.post(f"{url}/api/projects/widget/sessions").json()["id"]
        reload_mid_reply(url, sid, "Blink faster", entered)
        crew = httpx.get(f"{url}/api/sessions/{sid}").json()["replying"]["crew"]
        assert [(a["role"], a["task"], a["status"]) for a in crew["assignments"]] == [
            ("Firmware", "Blink faster", "working")]
        release.set()
        view = until(lambda: (v := httpx.get(f"{url}/api/sessions/{sid}").json())["replying"] is None and v,
                     "the reply never finished after the reload")
        assert view["messages"][-1]["content"] == "Firmware made it blink faster."
        assert view["messages"][-1]["crew"]["assignments"][0]["status"] == "done"
    finally:
        release.set()
        server.should_exit = True


def test_stop_still_ends_a_reply_the_page_left(projects_root, make_client):
    project(projects_root)
    entered, release = threading.Event(), threading.Event()
    lead = StubLLM(responder=blocking(entered, release, "Not shown: the user stopped it."))
    server, url = serve(make_client(llms={"Lead": lead}).app)
    try:
        sid = httpx.post(f"{url}/api/projects/widget/sessions").json()["id"]
        reload_mid_reply(url, sid, "Blink faster", entered)
        assert httpx.post(f"{url}/api/sessions/{sid}/stop").json() == {"stopping": True}
        release.set()
        view = until(lambda: (v := httpx.get(f"{url}/api/sessions/{sid}").json())["replying"] is None and v,
                     "the stopped reply never ended")
        assert view["messages"][0]["content"] == "Blink faster"
        assert view["messages"][1]["stopped"] is True
    finally:
        release.set()
        server.should_exit = True
