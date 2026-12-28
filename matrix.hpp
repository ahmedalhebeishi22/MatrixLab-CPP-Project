#ifndef MATRIXLAB_MATRIX_HPP
#define MATRIXLAB_MATRIX_HPP

#include <complex>
#include <cstddef>
#include <cstdint>
#include <vector>

using Scalar = std::complex<float>;

class Matrix {
public:
    static constexpr std::size_t maxDimension = 100;

    Matrix(std::size_t rows, std::size_t columns);
    std::size_t rows() const { return rows_; }
    std::size_t columns() const { return columns_; }
    Scalar& operator()(std::size_t row, std::size_t column);
    const Scalar& operator()(std::size_t row, std::size_t column) const;

private:
    std::size_t rows_;
    std::size_t columns_;
    std::vector<Scalar> entries_;
};

Matrix add(const Matrix& left, const Matrix& right);
Matrix subtract(const Matrix& left, const Matrix& right);
Matrix multiply(const Matrix& left, const Matrix& right);
Matrix transpose(const Matrix& matrix);
Matrix power(const Matrix& matrix, std::uint64_t exponent);
Scalar determinant(const Matrix& matrix);
Matrix inverse(const Matrix& matrix);
Matrix divide(const Matrix& left, const Matrix& right);

#endif
