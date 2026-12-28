// Student contribution and completion require confirmation.
#include "matrix_io.hpp"

#include <iostream>
#include <stdexcept>

int main() {
    const Matrix requiresSwap = parseMatrix("[0 i;1+i 2]");
    const Matrix singular = parseMatrix("[1 2;2 4]");
    const bool pivotResultMatches = formatScalar(determinant(requiresSwap)) == "1-i";
    const bool zeroDeterminant = formatScalar(determinant(singular)) == "0";
    bool rectangularInputRejected = false;
    try {
        determinant(parseMatrix("[1 2]"));
    } catch (const std::invalid_argument&) {
        rectangularInputRejected = true;
    }
    const bool passed = pivotResultMatches && zeroDeterminant && rectangularInputRejected;
    std::cout << (passed ? "PASS" : "FAIL") << " Determinant and pivot selection\n";
    return passed ? 0 : 1;
}
