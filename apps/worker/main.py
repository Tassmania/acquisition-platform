from http.server import BaseHTTPRequestHandler, HTTPServer

HEALTH_BODY = b'{"status":"ok"}'


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(HEALTH_BODY)))
            self.end_headers()
            self.wfile.write(HEALTH_BODY)
            return
        self.send_response(404)
        self.end_headers()


def main() -> None:
    server = HTTPServer(("0.0.0.0", 8081), HealthHandler)
    server.serve_forever()


if __name__ == "__main__":
    main()
