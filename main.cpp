#include "matrix_io.hpp"

#include <iostream>
#include <limits>
#include <stdexcept>

namespace {
std::string readLine() {
    std::string line;
    if (!std::getline(std::cin, line)) {
        throw std::invalid_argument("Missing input line");
    }
    if (!line.empty() && line.back() == '\r') {
        line.pop_back();
    }
    return line;
}

std::uint64_t parseExponent(const std::string& token) {
    const std::size_t firstDigit = !token.empty() && token.front() == '+' ? 1 : 0;
    if (firstDigit == token.size() ||
        token.find_first_not_of("0123456789", firstDigit) != std::string::npos) {
        throw std::invalid_argument("Expected a positive integer exponent");
    }
    const unsigned long long exponent = std::stoull(token);
    if (exponent == 0 || exponent > std::numeric_limits<std::uint64_t>::max()) {
        throw std::invalid_argument("Expected a positive integer exponent");
    }
    return static_cast<std::uint64_t>(exponent);
}

std::string runOperation() {
    const Matrix first = parseMatrix(readLine());
    const std::string operation = readLine();
    if (operation.size() != 1) {
        throw std::invalid_argument("Expected one operator");
    }
    switch (operation.front()) {
    case '+': return formatMatrix(add(first, parseMatrix(readLine())));
    case '-': return formatMatrix(subtract(first, parseMatrix(readLine())));
    case '*': return formatMatrix(multiply(first, parseMatrix(readLine())));
    case '/': return formatMatrix(divide(first, parseMatrix(readLine())));
    case 'T': return formatMatrix(transpose(first));
    case '^': return formatMatrix(power(first, parseExponent(readLine())));
    case 'D': return formatScalar(determinant(first));
    case 'I': return formatMatrix(inverse(first), true);
    default: throw std::invalid_argument("Unknown operator");
    }
}
}

int main() {
    try {
        const std::string result = runOperation();
        std::cout << result;
    } catch (const std::logic_error&) {
        std::cout << "ERROR";
    } catch (const std::overflow_error&) {
        std::cout << "ERROR";
    }
}
