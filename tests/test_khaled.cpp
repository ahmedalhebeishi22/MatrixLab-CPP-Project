// Student contribution and completion require confirmation.
#include "matrix_io.hpp"

#include <iostream>
#include <stdexcept>

int main() {
    const Matrix a = parseMatrix("[1+i 2;-i 3]");
    const Matrix b = parseMatrix("[i 1;1 2i]");
    const bool sumMatches = formatMatrix(add(a, b)) == "[1+2i 3;1-i 3+2i]";
    const bool differenceMatches = formatMatrix(subtract(a, b)) == "[1 1;-1-i 3-2i]";
    const bool transposeMatches = formatMatrix(transpose(parseMatrix("[i 2]"))) == "[i;2]";
    bool mismatchRejected = false;
    try {
        add(a, parseMatrix("[1 2]"));
    } catch (const std::invalid_argument&) {
        mismatchRejected = true;
    }
    const bool passed = sumMatches && differenceMatches && transposeMatches && mismatchRejected;
    std::cout << (passed ? "PASS" : "FAIL") << " Addition, subtraction, and transpose\n";
    return passed ? 0 : 1;
}
