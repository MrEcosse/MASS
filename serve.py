#!/usr/bin/env python3
"""Serve MASS to the browser on this computer.

    python3 serve.py            http://localhost:8000, only reachable from this computer
    python3 serve.py 8080       another port

Like `python3 -m http.server`, but it tells the browser to check for newer files every time it loads them
(an unchanged file costs a quick "not modified" reply), so after updating MASS a normal refresh shows the new
version instead of a mix of new and old files. It serves the folder this file is in, bound to 127.0.0.1 so
that config.js (which holds your token) can't be fetched from other computers on the network.
"""
import functools, http.server, pathlib, sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
ROOT = pathlib.Path(__file__).resolve().parent


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')   # may keep a copy, but must ask first whether it changed
        super().end_headers()

    def log_message(self, fmt, *args):   # quiet: only errors
        if args and str(args[1])[:1] in '45':
            super().log_message(fmt, *args)


if __name__ == '__main__':
    server = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Handler, directory=str(ROOT)))
    print(f'MASS: http://localhost:{PORT}/  (Ctrl+C to stop)')
    try: server.serve_forever()
    except KeyboardInterrupt: pass
