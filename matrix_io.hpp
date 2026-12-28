#ifndef MATRIXLAB_MATRIX_IO_HPP
#define MATRIXLAB_MATRIX_IO_HPP

#include "matrix.hpp"

#include <string>

Matrix parseMatrix(const std::string& line);
std::string formatScalar(Scalar value, bool inversePrecision = false);
std::string formatMatrix(const Matrix& matrix, bool inversePrecision = false);

#endif
