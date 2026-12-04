"""PROTOTYPE — throwaway. Build the Pattern Lab page and serve it.

Run: python prototypes/team_pattern_prototypes/serve.py [prefix]   (default bar)  ->  http://127.0.0.1:4190/
"""
import functools
import http.server
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


if __name__ == "__main__":
    build.main(sys.argv[1] if len(sys.argv) > 1 else "bar")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 4190), functools.partial(Quiet, directory=build.OUT))
    print("Pattern Lab  http://127.0.0.1:4190/   (Ctrl+C to stop)", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
