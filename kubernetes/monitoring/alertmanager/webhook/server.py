import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class WebhookHandler(BaseHTTPRequestHandler):

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)

        try:
            payload = json.loads(body)
            print(json.dumps(payload, indent=2), flush=True)

        except json.JSONDecodeError:
            print(body.decode("utf-8", errors="replace"), flush=True)

        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")


if __name__ == "__main__":
    print("Webhook receiver listening on port 5001", flush=True)

    HTTPServer(
        ("0.0.0.0", 5001),
        WebhookHandler
    ).serve_forever()
