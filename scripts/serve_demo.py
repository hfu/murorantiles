#!/usr/bin/env python3
"""Serve the local demo and PMTiles archive with HTTP Range support."""

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class RangeRequestHandler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def send_head(self):
        path = self.translate_path(self.path)
        if Path(path).is_dir():
            path = str(Path(path) / "index.html")
        try:
            file = open(path, "rb")
        except OSError:
            self.send_error(404, "File not found")
            return None
        size = Path(path).stat().st_size
        header = self.headers.get("Range")
        start, end, status = 0, size - 1, 200
        if header:
            try:
                unit, value = header.split("=", 1)
                first, last = value.split("-", 1)
                if unit != "bytes" or not first:
                    raise ValueError
                start = int(first)
                end = min(int(last), size - 1) if last else size - 1
                if start > end or start >= size:
                    raise ValueError
                status = 206
            except ValueError:
                file.close()
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return None
        self._range_start = start
        self._range_length = end - start + 1
        self.send_response(status)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(self._range_length))
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        return file

    def copyfile(self, source, outputfile):
        source.seek(self._range_start)
        remaining = self._range_length
        while remaining:
            chunk = source.read(min(64 * 1024, remaining))
            if not chunk:
                break
            outputfile.write(chunk)
            remaining -= len(chunk)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8000), lambda *args, **kwargs: RangeRequestHandler(*args, directory=str(ROOT), **kwargs))
    print("Serving http://127.0.0.1:8000/docs/ (PMTiles byte ranges enabled)")
    server.serve_forever()
