"""Focused console probes with expected results derived independently."""

from itertools import permutations
from pathlib import Path
from random import Random
from subprocess import PIPE, Popen, run
import math
import sys


def encode(rows):
    return "[" + ";".join(
        " ".join(f"{value.real:g}{value.imag:+g}i" for value in row) for row in rows
    ) + "]"


def decode(text):
    return [[complex(token.replace("i", "j")) for token in row.split()]
            for row in text[1:-1].split(";")]


def product(left, right):
    return [[sum(a * b for a, b in zip(row, column)) for column in zip(*right)]
            for row in left]


def reference_determinant(rows):
    # A permutation expansion provides a reference independent of elimination.
    size = len(rows)
    total = 0j
    for order in permutations(range(size)):
        swaps = sum(order[i] > order[j] for i in range(size) for j in range(i + 1, size))
        total += (-1) ** swaps * math.prod(rows[i][order[i]] for i in range(size))
    return total


def main():
    executable = str(Path(sys.argv[1]).resolve(strict=True))

    def execute(text):
        completed = run([executable], input=text.encode("ascii"), capture_output=True,
                        check=True, timeout=10)
        if completed.stderr:
            raise RuntimeError(completed.stderr)
        return completed.stdout.decode("ascii")

    probes = [
        ("pivot below threshold", "[1 0;1 1e-15]\nD\n", "0"),
        ("pivot above threshold", "[1 0;1 2e-14]\nD\n", "2e-14"),
        ("small independent row", "[9.31322574615478515625e-10 0;0 1]\nI\n", "[1073741824 0;0 1]"),
        ("all-zero row is singular", "[1 2;0 0]\nI\n", "ERROR"),
        ("transpose keeps imaginary signs", "[+i -i 1e-2-2e+1i]\nT\n", "[i;-i;0.01-20i]"),
        ("uppercase imaginary suffix", "[1+2I]\nT\n", "ERROR"),
        ("malformed imaginary suffix", "[1+2ii]\nT\n", "ERROR"),
        ("four-place rounding", "[6]\nI\n", "[0.1667]"),
        ("adaptive inverse significant digits", "[15000]\nI\n", "[6.666667e-05]"),
        ("small inverse component", "[20002]\nI\n", "[4.9995e-05]"),
        ("zero exponent is invalid", "[1]\n^\n0\n", "ERROR"),
        ("operator line rejects extra input", "[1]\nT junk\n", "ERROR"),
        ("operation ends after required lines", "[1]\nT\nextra\n", "[1]"),
        ("division intermediate exceeds float", "[1e-39]\n/\n[1e-39]\n", "ERROR"),
    ]
    for name, request, expected in probes:
        actual = execute(request)
        if actual != expected:
            raise AssertionError(f"{name}: expected {expected!r}, got {actual!r}")
        print(f"PASS probe: {name}")

    rng = Random(4721)
    checks = 0
    for size in range(2, 6):
        for _ in range(5):
            a = [[complex(rng.randint(-2, 2), rng.randint(-2, 2))
                  for _ in range(size)] for _ in range(size)]
            for i in range(size):
                a[i][i] += 4 * size
            b = [[complex(rng.randint(-3, 3), rng.randint(-3, 3))
                  for _ in range(size)] for _ in range(2)]

            expected = reference_determinant(a)
            det = complex(execute(encode(a) + "\nD\n").replace("i", "j"))
            if abs(det - expected) > 2e-7 * abs(expected):
                raise AssertionError((det, expected))

            inverse = decode(execute(encode(a) + "\nI\n"))
            identity = product(a, inverse)
            if max(abs(value - (i == j)) for i, row in enumerate(identity)
                   for j, value in enumerate(row)) >= 0.004:
                raise AssertionError(identity)

            quotient = decode(execute(encode(b) + "\n/\n" + encode(a) + "\n"))
            restored = product(quotient, a)
            if max(abs(x - y) for actual, expected_row in zip(restored, b)
                   for x, y in zip(actual, expected_row)) >= 0.00001:
                raise AssertionError(restored)
            checks += 3

    with Popen([executable], stdin=PIPE, stdout=PIPE, stderr=PIPE) as process:
        try:
            process.stdin.write(b"[2]\nT\n")
            process.stdin.flush()
            status = process.wait(timeout=5)
            if status != 0 or process.stdout.read() != b"[2]" or process.stderr.read():
                raise AssertionError("Unexpected response with standard input still open")
        finally:
            if process.poll() is None:
                process.kill()
    print("PASS probe: interactive result before EOF")
    print(f"Passed {len(probes) + 1} focused probes and {checks} independent numerical checks.")


if __name__ == "__main__":
    main()
