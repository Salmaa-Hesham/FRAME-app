"""Small, dependency-free HTTP service for the three-node Stage 1 lab.

This is a training stand-in for an API, not the FRAME Django application.
It reads only the existence of a readiness marker and never serves local files.
"""

import argparse
import ipaddress
import json
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


class LabHandler(BaseHTTPRequestHandler):
    server_version = "FrameStage1Lab/1.0"
    sys_version = ""

    def respond(self, *, head_only=False):
        path = urlsplit(self.path).path
        payload = {"lab": True, "component": "training-api", "node": self.server.node_name}
        if path in ("/healthz/", "/api/healthz/"):
            status = 200
            payload["alive"] = True
        elif path in ("/readyz/", "/api/readyz/"):
            payload["ready"] = self.server.ready_file.is_file()
            status = 200 if payload["ready"] else 503
        elif path == "/api/v1/catalog/":
            status = 200
            payload["results"] = [{"id": 1, "title": "The Last Frontier"}, {"id": 2, "title": "A World Below"}]
        else:
            status = 404
            payload["error"] = "No training route matches this path."
        body = (json.dumps(payload) + "\n").encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Lab-Node", self.server.node_name)
        self.end_headers()
        if not head_only:
            self.wfile.write(body)

    def do_GET(self):
        self.respond()

    def do_HEAD(self):
        self.respond(head_only=True)

    def log_message(self, message, *args):
        print(json.dumps({"node": self.server.node_name, "client": self.client_address[0], "message": message % args}), flush=True)


def port_number(value):
    port = int(value)
    if not 1024 <= port <= 65535:
        raise argparse.ArgumentTypeError("Use an unprivileged TCP port from 1024 to 65535.")
    return port


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bind", required=True, type=ipaddress.IPv4Address, help="The local IPv4 address to listen on.")
    parser.add_argument("--port", default=18081, type=port_number)
    parser.add_argument("--ready-file", required=True, type=Path, help="Readiness is 200 only while this file exists.")
    parser.add_argument("--node-name", default=socket.gethostname())
    arguments = parser.parse_args()
    with ThreadingHTTPServer((str(arguments.bind), arguments.port), LabHandler) as server:
        server.node_name = arguments.node_name
        server.ready_file = arguments.ready_file.expanduser().resolve()
        print(json.dumps({"lab": True, "listening": f"http://{arguments.bind}:{arguments.port}", "node": server.node_name}), flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Training API stopped.", flush=True)


if __name__ == "__main__":
    main()
