// Student contribution and completion require confirmation.
#include "matrix_io.hpp"

#include <iostream>
#include <stdexcept>

int main() {
    const Matrix matrix = parseMatrix("[1e-2+2e+1i -i;3 -0]");
    const bool dimensionsMatch = matrix.rows() == 2 && matrix.columns() == 2;
    const bool valuesMatch = matrix(0, 1) == Scalar(0, -1)
                          && formatMatrix(matrix) == "[0.01+20i -i;3 0]";
    bool raggedInputRejected = false;
    try {
        parseMatrix("[1 2;3]");
    } catch (const std::invalid_argument&) {
        raggedInputRejected = true;
    }
    const bool passed = dimensionsMatch && valuesMatch && raggedInputRejected;
    std::cout << (passed ? "PASS" : "FAIL") << " Matrix representation and I/O\n";
    return passed ? 0 : 1;
}
