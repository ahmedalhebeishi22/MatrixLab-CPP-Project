# MatrixLab

Computer Programming · Fall 2026

MatrixLab reads a matrix and an operator, then any required second matrix
or exponent. It supports addition (+), subtraction (-), multiplication (*), division (/), transpose (T), power (^), determinant (D), inverse (I), complex numbers,
and matrices up to 100 × 100. The console prints only its result or ERROR.

## Compile and run

Use a C++17 g++ compiler. Open PowerShell in this folder:

    g++ -std=c++17 -O2 -static -Wall -Wextra -Wpedantic main.cpp matrix.cpp matrix_io.cpp -o matrixlab.exe
    .\matrixlab.exe

Enter one item per line. For example, enter [1 2;3 4] and then T to get
[1 3;2 4]. For addition, enter [1 2], then +, then [3 4] to get [4 6]. On Linux, omit -static, use -o matrixlab, and run ./matrixlab.

## Verify

Python 3 runs the console verification tools:

    python verify.py .\matrixlab.exe
    python tests/numerical_review.py .\matrixlab.exe

To compile one individual reference test, substitute its filename and output
name in this example:

    g++ -std=c++17 -static -Wall -Wextra -Wpedantic -I. tests/test_ahmed.cpp matrix.cpp matrix_io.cpp -o test_ahmed.exe
    .\test_ahmed.exe

Build each test separately because each has its own main. The supplied tests
are centrally prepared reference programs. The course requires confirmation of
actual student contributions and individual demonstrations.

## Optional visualization

With Python 3 and g++ on PATH, run .\visualization\launch.cmd on Windows
or python visualization/server.py --open. It uses the same C++ engine and
starts on http://127.0.0.1:8765/. It is separate from the console program.

See [Academic Disclosure](<Academic Disclosure.md>) for the project assistance and reference test provenance.
