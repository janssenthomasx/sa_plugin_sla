# Fixture for spsla tests/test_unit_decl_sse_http.sla (reconstructed from the test's
# header comment): 127.0.0.1:18237; /events = fixed 70-byte two-event body in two
# chunks; /missing = 404, empty body.
import http.server, socketserver, time, sys
E1 = b"event: greet\ndata: hello\nid: 42\n\n"
E2 = b"retry: 1500\ndata: hello\ndata: world\n\n"
assert len(E1) + len(E2) == 70
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def _serve(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n: self.rfile.read(n)
        if self.path == "/events":
            self.send_response(200); self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", "70"); self.end_headers()
            self.wfile.write(E1); self.wfile.flush(); time.sleep(0.05)
            self.wfile.write(E2); self.wfile.flush()
        else:
            self.send_response(404); self.send_header("Content-Length", "0"); self.end_headers()
    do_GET = do_POST = _serve
    def log_message(self, *a): pass
class S(socketserver.ThreadingMixIn, http.server.HTTPServer): allow_reuse_address = True
S(("127.0.0.1", 18237), H).serve_forever()
