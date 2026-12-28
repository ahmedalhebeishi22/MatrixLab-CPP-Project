// Student contribution and completion require confirmation.
#include "matrix_io.hpp"

#include <iostream>
#include <stdexcept>

int main() {
    const Matrix a = parseMatrix("[1 2;3 4]");
    const Matrix b = parseMatrix("[5;6]");
    const Matrix upper = parseMatrix("[1 1;0 1]");
    const bool productMatches = formatMatrix(multiply(a, b)) == "[17;39]";
    const bool powerMatches = formatMatrix(power(upper, 5)) == "[1 5;0 1]";
    bool zeroExponentRejected = false;
    try {
        power(upper, 0);
    } catch (const std::invalid_argument&) {
        zeroExponentRejected = true;
    }
    const bool passed = productMatches && powerMatches && zeroExponentRejected;
    std::cout << (passed ? "PASS" : "FAIL") << " Multiplication and power\n";
    return passed ? 0 : 1;
}
