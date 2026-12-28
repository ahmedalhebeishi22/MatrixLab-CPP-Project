#include "matrix.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <stdexcept>

namespace {
using WideScalar = std::complex<double>;
using EliminationRows = std::vector<std::vector<WideScalar>>;

Scalar narrow(WideScalar value) {
    constexpr double limit = std::numeric_limits<float>::max();
    if (!std::isfinite(value.real()) || !std::isfinite(value.imag()) ||
        std::abs(value.real()) > limit || std::abs(value.imag()) > limit) {
        throw std::overflow_error("Matrix value exceeds float range");
    }
    return {static_cast<float>(value.real()), static_cast<float>(value.imag())};
}

void requireSquare(const Matrix& matrix) {
    if (matrix.rows() != matrix.columns()) {
        throw std::invalid_argument("Expected a square matrix");
    }
}

Matrix identity(std::size_t size) {
    Matrix result(size, size);
    for (std::size_t index = 0; index < size; ++index) {
        result(index, index) = 1.0f;
    }
    return result;
}

Matrix combine(const Matrix& left, const Matrix& right, double rightSign) {
    if (left.rows() != right.rows() || left.columns() != right.columns()) {
        throw std::invalid_argument("Expected matching dimensions");
    }
    Matrix result(left.rows(), left.columns());
    for (std::size_t row = 0; row < left.rows(); ++row) {
        for (std::size_t column = 0; column < left.columns(); ++column) {
            result(row, column) = narrow(WideScalar(left(row, column)) +
                                         rightSign * WideScalar(right(row, column)));
        }
    }
    return result;
}

EliminationRows copyForElimination(const Matrix& matrix) {
    EliminationRows rows(matrix.rows(), std::vector<WideScalar>(matrix.columns()));
    for (std::size_t row = 0; row < matrix.rows(); ++row) {
        for (std::size_t column = 0; column < matrix.columns(); ++column) {
            rows[row][column] = matrix(row, column);
        }
    }
    return rows;
}

std::vector<double> rowScales(const EliminationRows& rows) {
    std::vector<double> scales(rows.size());
    for (std::size_t row = 0; row < rows.size(); ++row) {
        for (WideScalar value : rows[row]) {
            scales[row] = std::max(scales[row], std::abs(value));
        }
    }
    return scales;
}

// Compare each candidate with the largest original entry in its row.
// A small row can still have a good pivot. Return rows.size() if none is usable.
std::size_t findPivot(const EliminationRows& rows,
                      const std::vector<double>& scales, std::size_t column) {
    constexpr double tolerance = 64 * std::numeric_limits<double>::epsilon();
    double bestRatio = tolerance;
    std::size_t bestRow = rows.size();
    for (std::size_t row = column; row < rows.size(); ++row) {
        if (scales[row] == 0.0) {
            continue;
        }
        const double ratio = std::abs(rows[row][column]) / scales[row];
        if (ratio > bestRatio) {
            bestRatio = ratio;
            bestRow = row;
        }
    }
    return bestRow;
}
}

Matrix::Matrix(std::size_t rows, std::size_t columns)
    : rows_(rows), columns_(columns) {
    if (rows == 0 || columns == 0 || rows > maxDimension || columns > maxDimension) {
        throw std::invalid_argument("Dimensions must be between 1 and 100");
    }
    entries_.resize(rows * columns);
}

Scalar& Matrix::operator()(std::size_t row, std::size_t column) {
    return entries_[row * columns_ + column];
}

const Scalar& Matrix::operator()(std::size_t row, std::size_t column) const {
    return entries_[row * columns_ + column];
}

Matrix add(const Matrix& left, const Matrix& right) {
    return combine(left, right, 1.0);
}

Matrix subtract(const Matrix& left, const Matrix& right) {
    return combine(left, right, -1.0);
}

Matrix multiply(const Matrix& left, const Matrix& right) {
    if (left.columns() != right.rows()) {
        throw std::invalid_argument("Incompatible multiplication dimensions");
    }
    Matrix result(left.rows(), right.columns());
    for (std::size_t row = 0; row < left.rows(); ++row) {
        for (std::size_t column = 0; column < right.columns(); ++column) {
            WideScalar sum{};
            for (std::size_t index = 0; index < left.columns(); ++index) {
                sum += WideScalar(left(row, index)) * WideScalar(right(index, column));
            }
            result(row, column) = narrow(sum);
        }
    }
    return result;
}

Matrix transpose(const Matrix& matrix) {
    Matrix result(matrix.columns(), matrix.rows());
    for (std::size_t row = 0; row < matrix.rows(); ++row) {
        for (std::size_t column = 0; column < matrix.columns(); ++column) {
            result(column, row) = matrix(row, column);
        }
    }
    return result;
}

Matrix power(const Matrix& matrix, std::uint64_t exponent) {
    requireSquare(matrix);
    if (exponent == 0) {
        throw std::invalid_argument("Expected a positive exponent");
    }

    // Halve the exponent and square the factor each time.
    // An odd exponent contributes one copy of the current factor.
    Matrix result = identity(matrix.rows());
    Matrix factor = matrix;
    while (exponent > 0) {
        if (exponent % 2 == 1) {
            result = multiply(result, factor);
        }
        exponent /= 2;
        if (exponent > 0) {
            factor = multiply(factor, factor);
        }
    }
    return result;
}

Scalar determinant(const Matrix& matrix) {
    requireSquare(matrix);
    EliminationRows rows = copyForElimination(matrix);
    std::vector<double> scales = rowScales(rows);
    const std::size_t size = rows.size();
    WideScalar product = 1.0;
    int productExponent = 0;

    for (std::size_t column = 0; column < size; ++column) {
        const std::size_t pivotRow = findPivot(rows, scales, column);
        if (pivotRow == size) {
            return {};
        }
        if (pivotRow != column) {
            std::swap(rows[pivotRow], rows[column]);
            std::swap(scales[pivotRow], scales[column]);
            product = -product;
        }

        const WideScalar pivot = rows[column][column];
        // Keep the product and its power-of-two scale separate so a large
        // early product can still be canceled by smaller pivots later.
        product *= pivot;
        int shift = 0;
        std::frexp(std::abs(product), &shift);
        product = {std::ldexp(product.real(), -shift),
                   std::ldexp(product.imag(), -shift)};
        productExponent += shift;

        for (std::size_t row = column + 1; row < size; ++row) {
            const WideScalar factor = rows[row][column] / pivot;
            for (std::size_t entry = column + 1; entry < size; ++entry) {
                rows[row][entry] -= factor * rows[column][entry];
            }
            rows[row][column] = 0.0;
        }
    }
    return narrow({std::ldexp(product.real(), productExponent),
                   std::ldexp(product.imag(), productExponent)});
}

Matrix inverse(const Matrix& matrix) {
    requireSquare(matrix);
    EliminationRows rows = copyForElimination(matrix);
    std::vector<double> scales = rowScales(rows);
    const std::size_t size = rows.size();
    for (std::size_t row = 0; row < size; ++row) {
        rows[row].resize(2 * size);
        rows[row][size + row] = 1.0;
    }

    // Turn the left half of [A | I] into the identity. The same row
    // operations turn the right half into the inverse.
    for (std::size_t column = 0; column < size; ++column) {
        const std::size_t pivotRow = findPivot(rows, scales, column);
        if (pivotRow == size) {
            throw std::domain_error("Singular matrix");
        }
        std::swap(rows[pivotRow], rows[column]);
        std::swap(scales[pivotRow], scales[column]);

        const WideScalar pivot = rows[column][column];
        for (std::size_t entry = column + 1; entry < 2 * size; ++entry) {
            rows[column][entry] /= pivot;
        }
        rows[column][column] = 1.0;

        for (std::size_t row = 0; row < size; ++row) {
            if (row == column) {
                continue;
            }
            const WideScalar factor = rows[row][column];
            for (std::size_t entry = column + 1; entry < 2 * size; ++entry) {
                rows[row][entry] -= factor * rows[column][entry];
            }
            rows[row][column] = 0.0;
        }
    }

    Matrix result(size, size);
    for (std::size_t row = 0; row < size; ++row) {
        for (std::size_t column = 0; column < size; ++column) {
            result(row, column) = narrow(rows[row][size + column]);
        }
    }
    return result;
}

Matrix divide(const Matrix& left, const Matrix& right) {
    requireSquare(right);
    if (left.columns() != right.rows()) {
        throw std::invalid_argument("Incompatible division dimensions");
    }
    return multiply(left, inverse(right));
}
