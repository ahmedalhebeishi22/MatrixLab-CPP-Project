"""Run exact-output regression tests against an already compiled MatrixLab."""

import argparse
from pathlib import Path
import subprocess


def matrix(rows):
    return "[" + ";".join(" ".join(map(str, row)) for row in rows) + "]"


def cases():
    yield "official", "1 addition", "[1 -2.5 3;4 5.25 6;7 8 9.12]\n+\n[3 4.2 10.2;12 -1 0;67 2 13]", "[4 1.7 13.2;16 4.25 6;74 10 22.12]"
    yield "official", "2 power", "[1 -2.5;4 5.2]\n^\n2", "[-9 -15.5;24.8 17.04]"
    yield "official", "3 transpose", "[1 -2.5;4 5.2]\nT", "[1 4;-2.5 5.2]"
    yield "official", "4 determinant", "[1 -2.5;4 5.2]\nD", "15.2"
    yield "official", "5 inverse", "[1 -2.5;4 5.2]\nI", "[0.3421 0.1645;-0.2632 0.0658]"
    yield "official", "6 ragged matrix", "[1 -2.5 10;4 5.2]", "ERROR"
    yield "official", "7 rectangular determinant", "[1 -2.5 10;4 5.2 12]\nD", "ERROR"
    yield "official", "8 multiplication mismatch", "[1 -2.5 3;4 5.25 6;7 8 9.12]\n*\n[3 4.2 10.2;12 -1 0]", "ERROR"

    yield "real", "addition", "[1 -2]\n+\n[-1 5]", "[0 3]"
    yield "real", "subtraction", "[1 -2;3 4]\n-\n[5 6;-1 4]", "[-4 -8;4 0]"
    yield "real", "multiplication", "[1 2 3;4 5 6]\n*\n[7 8;9 10;11 12]", "[58 64;139 154]"
    yield "real", "rectangular transpose and CRLF", "[1 2 3;4 5 6]\r\nT\r", "[1 4;2 5;3 6]"
    yield "real", "power", "[1 1;0 1]\n^\n31", "[1 31;0 1]"
    yield "real", "determinant with row swap", "[0 2;3 4]\nD", "-6"
    yield "real", "inverse with row swap", "[0 2;4 0]\nI", "[0 0.25;0.5 0]"
    yield "real", "division order", "[10 7]\n/\n[2 1;0 1]", "[5 2]"

    yield "complex", "addition with scientific notation", "[1e-2+2e+1i i -i]\n+\n[-1e-2-20i +i 2]", "[0 2i 2-i]"
    yield "complex", "subtraction", "[1+i 2-i]\n-\n[i -3+2i]", "[1 5-3i]"
    yield "complex", "multiplication", "[1+i 2;-i 3]\n*\n[i;1-i]", "[1-i;4-3i]"
    yield "complex", "transpose without conjugation", "[i 1-2i;-i 3]\nT", "[i -i;1-2i 3]"
    yield "complex", "power", "[i 1;0 i]\n^\n3", "[-i -3;0 -i]"
    yield "complex", "determinant with row swap", "[0 i;1+i 2]\nD", "1-i"
    yield "complex", "inverse", "[1+i 1;0 1-i]\nI", "[0.5-0.5i -0.5;0 0.5+0.5i]"
    yield "complex", "division order", "[2 0]\n/\n[1+i 1;0 1-i]", "[1-i -1]"

    for name, given in {
        "missing matrix": "",
        "missing operator": "[1]",
        "missing operand": "[1]\n+",
        "missing exponent": "[1]\n^",
        "unknown operator": "[1]\nx",
        "junk after operator": "[1]\nT extra",
        "multiple operators": "[1]\n++\n[1]",
        "empty matrix": "[]\nT",
        "empty first row": "[;1]\nT",
        "empty middle row": "[1;;1]\nT",
        "empty final row": "[1;]\nT",
        "empty first element": "[ 1]\nT",
        "empty final element": "[1 ]\nT",
        "repeated spaces": "[1  2]\nT",
        "tab separator": "[1\t2]\nT",
        "comma": "[1,2]\nT",
        "missing bracket": "[1\nT",
        "extra bracket": "[[1]]\nT",
        "trailing matrix text": "[1]x\nT",
        "partial float": "[1.2q]\nT",
        "multiple signs": "[+-1]\nT",
        "partial scientific notation": "[1e+]\nT",
        "multiple complex signs": "[1+-2i]\nT",
        "embedded imaginary suffix": "[2i+1]\nT",
        "complex with internal spaces": "[1 + i]\nT",
        "hexadecimal float": "[0x1p2]\nT",
        "NaN": "[nan]\nT",
        "infinity": "[inf]\nT",
        "input outside float range": "[1e100]\nT",
        "multiply outside float range": "[1e30]\n*\n[1e30]",
        "addition mismatch": "[1 2]\n+\n[1;2]",
        "subtraction mismatch": "[1;2]\n-\n[1]",
        "division mismatch": "[1 2]\n/\n[1]",
        "nonsquare divisor": "[1]\n/\n[1 2]",
        "nonsquare inverse": "[1 2]\nI",
        "nonsquare power": "[1 2]\n^\n1",
        "singular inverse": "[1 2;2 4]\nI",
        "singular complex divisor": "[1 2]\n/\n[1+i 2+2i;2i 4i]",
        "zero exponent": "[1]\n^\n0",
        "negative exponent": "[1]\n^\n-1",
        "fractional exponent": "[1]\n^\n1.5",
        "scientific exponent": "[1]\n^\n1e2",
        "extra exponent token": "[1]\n^\n1 2",
        "exponent out of range": "[1]\n^\n18446744073709551616",
        "101 rows": matrix([[1]] * 101) + "\nT",
        "101 columns": matrix([[1] * 101]) + "\nT",
    }.items():
        yield "invalid", name, given, "ERROR"

    yield "edge", "singular complex determinant", "[1+i 2+2i;2i 4i]\nD", "0"
    yield "edge", "zero complex determinant", "[0]\nD", "0"
    yield "edge", "one-by-one inverse", "[3]\nI", "[0.3333]"
    yield "edge", "tiny inverse output is preserved", "[1e20]\nI", "[1e-20]"
    yield "edge", "adaptive inverse for small positive value", "[15000]\nI", "[6.666667e-05]"
    yield "edge", "adaptive inverse preserves sign", "[-15000]\nI", "[-6.666667e-05]"
    yield "edge", "adaptive formatting of imaginary component", "[15000i]\nI", "[-6.666667e-05i]"
    yield "edge", "tiny independent pivot", "[1e-20 0;0 1]\nD", "1e-20"
    yield "edge", "near-singular but invertible", "[1 1;1 1.000001]\nD", "9.536743e-07"
    yield "edge", "maximum unsigned exponent", "[-1]\n^\n18446744073709551615", "[-1]"
    yield "edge", "optional plus on exponent", "[5]\n^\n+1", "[5]"
    yield "edge", "negative zero", "[-0 -0i]\nT", "[0;0]"

    size = 100
    identity = matrix([[int(row == col) for col in range(size)] for row in range(size)])
    dense = matrix([[1] * size for _ in range(size)])
    dense_complex = matrix([["1+i"] * size for _ in range(size)])
    dense_square = matrix([["200i"] * size for _ in range(size)])
    dense_invertible = matrix([[1 + int(row == col) for col in range(size)] for row in range(size)])
    dense_inverse = matrix([["0.9901" if row == col else "-0.0099" for col in range(size)] for row in range(size)])
    twos = matrix([[2] * size for _ in range(size)])
    zeros = matrix([[0] * size for _ in range(size)])
    hundreds = matrix([[100] * size for _ in range(size)])
    pivoting_matrix = matrix([[int(row + col == size - 1) for col in range(size)] for row in range(size)])
    # These are exactly 2**30 and 2**-30 in float. The first 50 pivots
    # overflow an unscaled double product, but the full determinant is 1.
    diagonal = ["1073741824"] * 50 + ["0.000000000931322574615478515625"] * 50
    mixed_scale_diagonal = matrix([
        [diagonal[row] if row == col else 0 for col in range(size)]
        for row in range(size)
    ])
    complex_column = matrix([["i"]] * size)
    complex_row = matrix([["i"] * size])
    yield "maximum", "addition", f"{dense}\n+\n{dense}", twos
    yield "maximum", "subtraction", f"{dense}\n-\n{dense}", zeros
    yield "maximum", "dense multiplication", f"{dense}\n*\n{dense}", hundreds
    yield "maximum", "dense complex multiplication", f"{dense_complex}\n*\n{dense_complex}", dense_square
    yield "maximum", "complex rectangular transpose", f"{complex_column}\nT", complex_row
    yield "maximum", "dense power", f"{dense}\n^\n2", hundreds
    yield "maximum", "determinant with large and small pivots", f"{mixed_scale_diagonal}\nD", "1"
    yield "maximum", "dense determinant", f"{dense_invertible}\nD", "101"
    yield "maximum", "inverse with row swaps", f"{pivoting_matrix}\nI", pivoting_matrix
    yield "maximum", "dense inverse", f"{dense_invertible}\nI", dense_inverse
    yield "maximum", "division", f"{pivoting_matrix}\n/\n{pivoting_matrix}", identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    executable = parser.parse_args().executable.resolve(strict=True)
    totals = {}
    failed = 0
    for category, name, given, expected in cases():
        result = subprocess.run(
            [str(executable)], input=(given + "\n" if given else "").encode("ascii"),
            capture_output=True, timeout=10, check=False,
        )
        passed = result.returncode == 0 and result.stdout == expected.encode("ascii") and not result.stderr
        print(f"{'PASS' if passed else 'FAIL'} {category}: {name}")
        if not passed:
            print(f"  expected {expected[:160]!r}; got {result.stdout[:160]!r}")
            print(f"  exit {result.returncode}; stderr {result.stderr[:160]!r}")
        count, passes = totals.get(category, (0, 0))
        totals[category] = count + 1, passes + int(passed)
        failed += int(not passed)

    for category, (count, passes) in totals.items():
        print(f"{category}: {passes}/{count}")
    print(f"Total: {sum(passes for _, passes in totals.values())}/{sum(count for count, _ in totals.values())}")
    return int(failed != 0)


if __name__ == "__main__":
    raise SystemExit(main())
