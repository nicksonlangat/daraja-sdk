from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from django.core.management.base import BaseCommand


class _CallbackHandler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        try:
            payload = json.loads(body)
            self.server.stdout_ref.write(  # type: ignore[attr-defined]
                f"\n[M-Pesa Callback] POST {self.path}\n"
                + json.dumps(payload, indent=2)
                + "\n"
            )
            self.server.stdout_ref.flush()  # type: ignore[attr-defined]
        except Exception:
            pass

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"ResultCode":0,"ResultDesc":"Accepted"}')

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass  # Silence default access log


class Command(BaseCommand):
    help = "Start a local HTTP server to receive and print M-Pesa callbacks (dev only)."

    def add_arguments(self, parser):  # type: ignore[override]
        parser.add_argument(
            "--port",
            type=int,
            default=8001,
            help="Port to listen on (default: 8001)",
        )
        parser.add_argument(
            "--host",
            default="0.0.0.0",
            help="Host to bind (default: 0.0.0.0)",
        )

    def handle(self, *args: object, **options: object) -> None:
        host = str(options["host"])
        port = int(options["port"])  # type: ignore[arg-type]

        server = HTTPServer((host, port), _CallbackHandler)
        server.stdout_ref = self.stdout  # type: ignore[attr-defined]

        self.stdout.write(
            self.style.SUCCESS(f"Listening for M-Pesa callbacks on http://{host}:{port}/ ...")
        )
        self.stdout.write("Press Ctrl+C to stop.\n")

        try:
            server.serve_forever()
        except KeyboardInterrupt:
            self.stdout.write("\nStopped.")
