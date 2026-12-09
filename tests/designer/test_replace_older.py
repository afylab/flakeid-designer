"""(2026-12-08a) Opening the designer while an older version's server still runs on the port (after Update…): the old
one restarts itself on the updated files (/api/update/restart) before the page opens."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import flakeid_designer.__main__ as M


def _fake(version):
    st = dict(v=version, restarts=0)

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _j(self, d):
            b = json.dumps(d).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            self._j(dict(app=M.APP, version=st["v"]))

        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length") or 0))
            st["restarts"] += 1
            st["v"] = M.VERSION                       # (restarted on the new files)
            self._j(dict(restart=True))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, st


def test_older_restarted():
    srv, st = _fake("2026-01-01a")
    try:
        assert M.replace_older(srv.server_address[1], wait_s=5) is True and st["restarts"] == 1
    finally:
        srv.shutdown()


def test_same_or_newer_left_alone():
    for v in (M.VERSION, "2099-01-01a"):
        srv, st = _fake(v)
        try:
            assert M.replace_older(srv.server_address[1], wait_s=1) is False and st["restarts"] == 0
        finally:
            srv.shutdown()
