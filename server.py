"""Local-only server for the Walk with Us Whisper demonstration.

Set OPENAI_API_KEY before starting. The key remains on this machine and is never
sent to the browser. Run: python server.py
"""

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib import request
import json
import mimetypes
import os
import uuid

ROOT = Path(__file__).resolve().parent


class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        return str(ROOT / path.lstrip("/"))

    def do_GET(self):
        if self.path == "/api/status":
            self.send_json({"ready": bool(os.environ.get("OPENAI_API_KEY"))})
            return
        return super().do_GET()

    def do_POST(self):
        if self.path != "/api/transcribe":
            self.send_error(404)
            return
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            self.send_json({"error": "OPENAI_API_KEY is not configured on the local server."}, 503)
            return
        try:
            length = int(self.headers["Content-Length"])
            audio = self.rfile.read(length)
            content_type = self.headers.get("Content-Type", "audio/webm")
            extension = mimetypes.guess_extension(content_type.split(";")[0]) or ".webm"
            boundary = f"----WalkWithUs{uuid.uuid4().hex}"
            parts = [
                f"--{boundary}\r\nContent-Disposition: form-data; name=\"model\"\r\n\r\nwhisper-1\r\n".encode(),
                f"--{boundary}\r\nContent-Disposition: form-data; name=\"language\"\r\n\r\nth\r\n".encode(),
                f"--{boundary}\r\nContent-Disposition: form-data; name=\"prompt\"\r\n\r\nคำภาษาใต้และคำท่องเที่ยวท้องถิ่น\r\n".encode(),
                f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"recording{extension}\"\r\nContent-Type: {content_type}\r\n\r\n".encode(),
                audio,
                f"\r\n--{boundary}--\r\n".encode(),
            ]
            api_request = request.Request(
                "https://api.openai.com/v1/audio/transcriptions",
                data=b"".join(parts),
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": f"multipart/form-data; boundary={boundary}"},
                method="POST",
            )
            with request.urlopen(api_request, timeout=60) as response:
                self.send_json(json.loads(response.read().decode("utf-8")))
        except Exception as error:
            detail = getattr(error, "read", lambda: b"")().decode("utf-8", "replace") if hasattr(error, "read") else str(error)
            self.send_json({"error": detail or "Transcription request failed."}, 502)

    def send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    print("Walk with Us demo: http://localhost:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
