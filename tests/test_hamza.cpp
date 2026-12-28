// Student contribution and completion require confirmation.
#include "matrix_io.hpp"

#include <iostream>
#include <stdexcept>

int main() {
    const Matrix a = parseMatrix("[0 2;4 0]");
    const Matrix inverted = inverse(a);
    const bool inverseMatches = formatMatrix(inverted, true) == "[0 0.25;0.5 0]";
    const bool identityMatches = formatMatrix(multiply(a, inverted)) == "[1 0;0 1]";
    const Matrix left = parseMatrix("[10 7]");
    const Matrix divisor = parseMatrix("[2 1;0 1]");
    const bool divisionMatches = formatMatrix(divide(left, divisor)) == "[5 2]";
    bool singularDivisorRejected = false;
    try {
        divide(left, parseMatrix("[1 2;2 4]"));
    } catch (const std::domain_error&) {
        singularDivisorRejected = true;
    }
    const bool passed = inverseMatches && identityMatches && divisionMatches && singularDivisorRejected;
    std::cout << (passed ? "PASS" : "FAIL") << " Inverse and division\n";
    return passed ? 0 : 1;
}
