#include "matrix_io.hpp"

#include <charconv>
#include <cmath>
#include <iomanip>
#include <locale>
#include <sstream>
#include <stdexcept>
#include <vector>

namespace {
float parseReal(const std::string& token) {
    const bool hasPlus = !token.empty() && token.front() == '+';
    const std::size_t start = hasPlus ? 1 : 0;
    if (start == token.size() || (hasPlus && token[start] == '-')) {
        throw std::invalid_argument("Missing number");
    }

    // This conversion uses a decimal point regardless of the computer's locale.
    // It also accepts very small floats that are still representable.
    float value = 0.0f;
    const char* begin = token.c_str() + start;
    const char* end = token.c_str() + token.size();
    const auto result = std::from_chars(begin, end, value, std::chars_format::general);
    if (result.ec != std::errc{} || result.ptr != end || !std::isfinite(value)) {
        throw std::invalid_argument("Invalid float");
    }
    return value;
}

float parseImaginaryCoefficient(const std::string& token) {
    if (token.empty() || token == "+") {
        return 1.0f;
    }
    if (token == "-") {
        return -1.0f;
    }
    return parseReal(token);
}

Scalar parseScalar(std::string token) {
    if (token.empty() || token.back() != 'i') {
        return {parseReal(token), 0.0f};
    }

    token.pop_back();
    for (std::size_t index = 1; index < token.size(); ++index) {
        const char character = token[index];
        const char previous = token[index - 1];
        if ((character == '+' || character == '-') && previous != 'e' && previous != 'E') {
            return {parseReal(token.substr(0, index)),
                    parseImaginaryCoefficient(token.substr(index))};
        }
    }
    return {0.0f, parseImaginaryCoefficient(token)};
}

std::string formatReal(float value, bool inversePrecision) {
    if (value == 0.0f) {
        return "0";
    }
    std::ostringstream output;
    output.imbue(std::locale::classic());
    if (inversePrecision) {
        // Use four decimal places only when rounding changes the value by at most 0.1%.
        const double unrounded = value;
        const double rounded = std::round(unrounded * 10000.0) / 10000.0;
        if (std::abs(rounded - unrounded) <= 0.001 * std::abs(unrounded)) {
            output << std::fixed << std::setprecision(4) << value;
            std::string text = output.str();
            while (text.back() == '0') {
                text.pop_back();
            }
            if (text.back() == '.') {
                text.pop_back();
            }
            return text;
        }
    }
    output << std::setprecision(7) << value;
    return output.str();
}

}

Matrix parseMatrix(const std::string& line) {
    if (line.size() < 3 || line.front() != '[' || line.back() != ']') {
        throw std::invalid_argument("Expected a bracketed matrix");
    }
    std::vector<Scalar> entries;
    std::size_t rows = 0;
    std::size_t columns = 0;
    std::size_t columnsInRow = 0;
    std::size_t tokenStart = 1;
    const std::size_t closingBracket = line.size() - 1;

    // A space ends one number. A semicolon or the closing bracket also ends a row.
    for (std::size_t index = 1; index <= closingBracket; ++index) {
        const bool endOfRow = line[index] == ';' || index == closingBracket;
        if (!endOfRow && line[index] != ' ') {
            continue;
        }
        if (++columnsInRow > Matrix::maxDimension) {
            throw std::invalid_argument("Too many columns");
        }
        entries.push_back(parseScalar(line.substr(tokenStart, index - tokenStart)));
        tokenStart = index + 1;
        if (endOfRow) {
            if (++rows > Matrix::maxDimension) {
                throw std::invalid_argument("Too many rows");
            }
            if (rows == 1) {
                columns = columnsInRow;
            } else if (columnsInRow != columns) {
                throw std::invalid_argument("Unequal row lengths");
            }
            columnsInRow = 0;
        }
    }

    Matrix matrix(rows, columns);
    for (std::size_t row = 0; row < rows; ++row) {
        for (std::size_t column = 0; column < columns; ++column) {
            matrix(row, column) = entries[row * columns + column];
        }
    }
    return matrix;
}

std::string formatScalar(Scalar value, bool inversePrecision) {
    const std::string real = formatReal(value.real(), inversePrecision);
    const std::string imaginary = formatReal(std::abs(value.imag()), inversePrecision);
    if (imaginary == "0") {
        return real;
    }
    std::string result;
    if (real != "0") {
        result = real;
    }
    if (value.imag() < 0.0f) {
        result += '-';
    } else if (!result.empty()) {
        result += '+';
    }
    if (imaginary != "1") {
        result += imaginary;
    }
    result += 'i';
    return result;
}

std::string formatMatrix(const Matrix& matrix, bool inversePrecision) {
    std::string result = "[";
    for (std::size_t row = 0; row < matrix.rows(); ++row) {
        if (row != 0) {
            result += ';';
        }
        for (std::size_t column = 0; column < matrix.columns(); ++column) {
            if (column != 0) {
                result += ' ';
            }
            result += formatScalar(matrix(row, column), inversePrecision);
        }
    }
    result += ']';
    return result;
}
