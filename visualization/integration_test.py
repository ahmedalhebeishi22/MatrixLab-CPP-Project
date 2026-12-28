"""Exercise the running localhost service using only the Python standard library."""

from collections import Counter
from http.client import HTTPConnection
from pathlib import Path
import argparse
import cmath
import json
import runpy


ROOT = Path(__file__).resolve().parent.parent


def request(port, method, path, payload=None, headers=None):
    connection = HTTPConnection("127.0.0.1", port, timeout=50)
    try:
        if payload is not None:
            payload = json.dumps(payload).encode("utf-8")
        connection.request(method, path, payload, headers or {})
        response = connection.getresponse()
        return response.status, response.read()
    finally:
        connection.close()


def calculate(port, **payload):
    status, body = request(port, "POST", "/api/calculate", payload, {"Content-Type": "application/json"})
    return status, json.loads(body)


def from_console(source):
    lines = source.splitlines()
    operation = lines[1] if len(lines) > 1 else ""
    payload = {"a": lines[0] if lines else "", "operation": operation}
    if len(lines) > 2 and operation:
        payload["exponent" if operation == "^" else "b"] = lines[2]
    return payload


def verify(port):
    base = runpy.run_path(str(ROOT / "verify.py"))
    totals = Counter()
    for category, name, source, expected in base["cases"]():
        status, data = calculate(port, **from_console(source))
        expected_status = {400, 422} if expected == "ERROR" else {200}
        assert status in expected_status and data.get("output") == expected, (category, name, status, data)
        totals[category] += 1
    for category, total in totals.items():
        print(f"PASS HTTP exact output: {category} {total}/{total}")

    status, data = request(port, "GET", "/api/demos")
    demos = json.loads(data)
    assert status == 200
    for demo in demos:
        _, data = calculate(port, **demo["request"])
        assert data["output"] == demo["expected"], demo["name"]
    print(f"PASS demonstration cases: {len(demos)}/{len(demos)}")

    matrix = base["matrix"]
    points = [complex(-3.3, -0.75), complex(3.4, 0.69), complex(0, 0)]
    for angle, scale in ((0, 1), (90, 1), (-90, 2), (30, 1.25), (180, 0.25)):
        phase = cmath.pi * angle / 180
        rotation = [[scale * cmath.cos(phase).real, -scale * cmath.sin(phase).real],
                    [scale * cmath.sin(phase).real, scale * cmath.cos(phase).real]]
        status, data = calculate(port, operation="*", a=matrix(rotation),
                                 b=matrix([[p.real for p in points], [p.imag for p in points]]))
        assert status == 200, data
        x, y = (row.split() for row in data["output"][1:-1].split(";"))
        for px, py, point in zip(x, y, points):
            assert abs(complex(float(px), float(py)) - point * cmath.rect(scale, phase)) < 2e-6
    print("PASS vehicle coordinate endpoint: identity, positive and negative rotation, scaling, and combined transform")

    for label, method, path, payload, headers, expected in (
        ("unknown path", "GET", "/missing", None, {}, 404),
        ("unexpected host", "GET", "/api/status", None, {"Host": "elsewhere.test"}, 403),
        ("foreign origin", "POST", "/api/calculate", {}, {"Origin": "http://elsewhere.test",
         "Content-Type": "application/json"}, 403),
        ("unsupported media", "POST", "/api/calculate", {}, {"Content-Type": "text/plain"}, 415),
        ("oversized body", "POST", "/api/calculate", None, {"Content-Type": "application/json",
         "Content-Length": "2097153"}, 413),
        ("embedded newline", "POST", "/api/calculate", {"a": "[1]\n[2]", "operation": "T"},
         {"Content-Type": "application/json"}, 400),
    ):
        actual, _ = request(port, method, path, payload, headers)
        assert actual == expected, (label, actual)
    print("PASS request validation and routing: 6/6")

    query = "?utm_source=chatgpt.com&return=%2F"
    for path in ("/", "/styles.css", "/app.js", "/api/status", "/api/demos"):
        expected = request(port, "GET", path)
        assert expected[0] == 200 and request(port, "GET", path + query) == expected, path
    payload = {"a": "[15000]", "operation": "I"}
    headers = {"Content-Type": "application/json"}
    plain = request(port, "POST", "/api/calculate", payload, headers)
    tagged = request(port, "POST", "/api/calculate" + query, payload, headers)
    assert plain == tagged and tagged[0] == 200 and json.loads(tagged[1])["output"] == "[6.666667e-05]"
    assert request(port, "GET", "/missing" + query)[0] == 404
    assert request(port, "GET", "/" + query, headers={"Host": "elsewhere.test"})[0] == 403
    foreign_origin = {**headers, "Origin": "http://elsewhere.test"}
    assert request(port, "POST", "/api/calculate" + query, payload, foreign_origin)[0] == 403
    print("PASS query routing: 9/9, including localhost and origin restrictions")

    status, data = request(port, "GET", "/api/verification" + query)
    evidence = json.loads(data)
    assert status == 200 and len(evidence["reports"]) == 2
    assert all(report["exitCode"] == 0 and report["output"] for report in evidence["reports"])
    coverage = {record["name"]: record for record in evidence["coverage"]}
    assert coverage["total"]["passed"] == sum(totals.values())
    assert all(coverage[key]["passed"] == total for key, total in totals.items())
    assert coverage["probes"]["passed"] == 15 and coverage["independent"]["passed"] == 60
    print("PASS active-engine evidence and per-category counts")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    verify(parser.parse_args().port)
