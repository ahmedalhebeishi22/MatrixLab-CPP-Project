"""Run MatrixLab's local browser interface against the production console executable."""

import argparse
from functools import lru_cache
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
from threading import BoundedSemaphore, Lock
from urllib.parse import urlsplit
import webbrowser


ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "visualization" / "web"
OPERATORS = "+-*^TDI/"
BINARY = "+-*/"
MAX_BODY = 2 * 1024 * 1024
MAX_INPUT_LINE = 700_000
SLOTS = BoundedSemaphore(4)
EVIDENCE_LOCK = Lock()
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}


def console_input(request):
    if not isinstance(request, dict):
        raise ValueError("Send a JSON object with an operator and its operands.")
    operation = request.get("operation")
    if not isinstance(operation, str) or len(operation) != 1 or operation not in OPERATORS:
        raise ValueError("Choose one of the eight supported operators.")
    fields = [("a", "Matrix A")]
    if operation in BINARY:
        fields.append(("b", "Matrix B"))
    elif operation == "^":
        fields.append(("exponent", "Exponent"))
    lines = []
    for key, label in fields:
        value = request.get(key)
        if (not isinstance(value, str) or not value or len(value) > MAX_INPUT_LINE
                or not value.isascii() or any(ord(character) < 32 for character in value)):
            raise ValueError(f"{label} must be one nonempty line of ASCII input.")
        lines.append(value)
    return "\n".join([lines[0], operation, *lines[1:]]) + "\n"


@lru_cache(maxsize=1)
def demos():
    cases = runpy.run_path(str(ROOT / "verify.py"))["cases"]
    entries = []
    for category, name, source, expected in cases():
        if category not in {"official", "complex"} and name not in {"singular inverse", "zero exponent"}:
            continue
        lines = source.splitlines()
        operation = lines[1] if len(lines) > 1 else "T"
        request = {"a": lines[0], "operation": operation}
        if operation in BINARY:
            request["b"] = lines[2]
        if operation == "^":
            request["exponent"] = lines[2]
        entries.append({"category": category, "name": name, "request": request, "expected": expected})
    return entries


@lru_cache(maxsize=1)
def verification(executable):
    sections = []
    reports = []
    for label, script in (
        ("Console regression", ROOT / "verify.py"),
        ("Independent numerical review", ROOT / "tests" / "numerical_review.py"),
    ):
        try:
            result = subprocess.run(
                [sys.executable, "-B", str(script), str(executable)],
                cwd=ROOT, capture_output=True, text=True, timeout=45, check=False,
                encoding="utf-8", errors="replace", shell=False,
            )
            reports.append({"label": label, "exitCode": result.returncode,
                            "output": result.stdout, "stderr": result.stderr})
            for name, passed, total in re.findall(
                    r"^(official|real|complex|invalid|edge|maximum|Total): (\d+)/(\d+)$",
                    result.stdout, re.MULTILINE):
                sections.append({"name": name.lower(), "passed": int(passed), "total": int(total)})
            independent = re.search(
                r"Passed (\d+) focused probes and (\d+) independent numerical checks\.", result.stdout
            )
            if independent and result.returncode == 0:
                probes, checks = (int(value) for value in independent.groups())
                sections += [{"name": "probes", "passed": probes, "total": probes},
                             {"name": "independent", "passed": checks, "total": checks}]
        except subprocess.TimeoutExpired:
            reports.append({"label": label, "exitCode": None, "output": "", "stderr": "Runner timed out."})
    return {"coverage": sections, "reports": reports}


class LocalServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 16

    def __init__(self, port, executable):
        self.executable = executable
        super().__init__(("127.0.0.1", port), Handler)

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(8)
        return connection, address


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, data, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(data)

    def json(self, status, data):
        self.respond(status, json.dumps(data).encode("utf-8"), "application/json; charset=utf-8")

    def allowed_host(self):
        host = self.headers.get("Host")
        port = self.server.server_port
        if host in {f"127.0.0.1:{port}", f"localhost:{port}"} or (
                port == 80 and host in {"127.0.0.1", "localhost"}):
            return True
        self.json(HTTPStatus.FORBIDDEN, {"error": "Open the application through its local address."})
        return False

    def request_path(self):
        try:
            target = urlsplit(self.path)
            if not target.scheme and not target.netloc and target.path.startswith("/"):
                return target.path
        except ValueError:
            pass
        self.json(HTTPStatus.BAD_REQUEST, {"error": "Invalid request path."})
        return None

    def do_GET(self):
        if not self.allowed_host():
            return
        path = self.request_path()
        if path is None:
            return
        if path in ASSETS:
            file_name, content_type = ASSETS[path]
            self.respond(HTTPStatus.OK, (WEB / file_name).read_bytes(), content_type)
        elif path == "/api/status":
            self.json(HTTPStatus.OK, {"engine": "C++17", "local": True})
        elif path == "/api/demos":
            self.json(HTTPStatus.OK, demos())
        elif path == "/api/verification":
            with EVIDENCE_LOCK:
                evidence = verification(self.server.executable)
            self.json(HTTPStatus.OK, evidence)
        else:
            self.json(HTTPStatus.NOT_FOUND, {"error": "Page not found."})

    def do_POST(self):
        if not self.allowed_host():
            return
        path = self.request_path()
        if path is None:
            return
        if path != "/api/calculate":
            self.json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})
            return
        origin = self.headers.get("Origin")
        if origin and origin != f"http://{self.headers.get('Host')}":
            self.json(HTTPStatus.FORBIDDEN, {"error": "Use the local MatrixLab page for this request."})
            return
        if self.headers.get_content_type() != "application/json":
            self.json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "Use application/json."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BODY:
                self.json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "Request is empty or too large."})
                return
            request = json.loads(self.rfile.read(length))
            source = console_input(request)
        except (ValueError, TimeoutError, RecursionError) as error:
            message = str(error) if type(error) is ValueError else "Could not read the calculation request."
            self.json(HTTPStatus.BAD_REQUEST, {"output": "ERROR", "error": message})
            return

        if not SLOTS.acquire(blocking=False):
            self.json(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Engine is busy. Try again in a moment."})
            return
        try:
            calculation = subprocess.run(
                [str(self.server.executable)], input=source.encode("ascii"), cwd=ROOT,
                capture_output=True, timeout=5, check=False, shell=False,
            )
            if calculation.returncode != 0 or calculation.stderr or not calculation.stdout:
                self.json(HTTPStatus.BAD_GATEWAY, {"error": "The C++ engine could not return a result."})
                return
            output = calculation.stdout.decode("ascii")
            if output == "ERROR":
                self.json(HTTPStatus.UNPROCESSABLE_ENTITY, {"output": output, "error": "The C++ engine returned ERROR."})
            else:
                self.json(HTTPStatus.OK, {"output": output})
        except subprocess.TimeoutExpired:
            self.json(HTTPStatus.GATEWAY_TIMEOUT, {"error": "The C++ calculation timed out."})
        except (OSError, UnicodeError):
            self.json(HTTPStatus.BAD_GATEWAY, {"error": "Unable to run the C++ engine."})
        finally:
            SLOTS.release()


def build_engine():
    build = ROOT / "visualization" / ".build"
    build.mkdir(exist_ok=True)
    executable = build / ("matrixlab.exe" if os.name == "nt" else "matrixlab")
    sources = ["main.cpp", "matrix.cpp", "matrix_io.cpp"]
    inputs = sources + ["matrix.hpp", "matrix_io.hpp"]
    if executable.is_file() and all((ROOT / name).stat().st_mtime <= executable.stat().st_mtime for name in inputs):
        return executable
    flags = ["-std=c++17", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Wconversion", "-Wshadow", "-Werror"]
    if os.name == "nt":
        flags.append("-static")
    staged = executable.with_name(f"matrixlab-{os.getpid()}{executable.suffix}")
    subprocess.run(["g++", *flags, *sources, "-o", str(staged)],
                   cwd=ROOT, check=True, timeout=90, shell=False)
    staged.replace(executable)
    return executable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--engine", type=Path, help="Use an existing, trusted MatrixLab executable.")
    parser.add_argument("--open", action="store_true", help="Open the local app in a browser.")
    args = parser.parse_args()
    try:
        executable = args.engine.resolve(strict=True) if args.engine else build_engine()
        if not executable.is_file():
            parser.error("The engine must be a file.")
        with LocalServer(args.port, executable) as server:
            url = f"http://127.0.0.1:{server.server_port}/"
            print(f"MatrixLab Visual Studio is running at {url}", flush=True)
            if args.open:
                webbrowser.open(url)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except (OSError, OverflowError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Could not start MatrixLab: {error}\n")


if __name__ == "__main__":
    main()
