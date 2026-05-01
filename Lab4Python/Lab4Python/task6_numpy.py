import numpy as np


def fmt(x):
    if abs(x) < 1e-10:
        x = 0
    return f"{x:.3f}".rstrip("0").rstrip(".")


def print_matrix(title, matrix):
    print(title)
    for row in matrix:
        row_text = "  ".join(f"{fmt(x):>8}" for x in row)
        print(row_text)
    print()


def print_vector(title, vector):
    print(title)
    row_text = "  ".join(f"{fmt(x):>8}" for x in vector)
    print(row_text)
    print()


def print_eigenvalues(title, values):
    print(title)
    for value in values:
        if abs(value.imag) < 1e-10:
            print(fmt(value.real))
        else:
            print(f"{fmt(value.real)} {'+' if value.imag >= 0 else '-'} {fmt(abs(value.imag))}i")
    print()


def run_task6():
    print()
    print("Задание 6. Операции NumPy")
    print()

    # 1. Умножение матриц A (3x5) и B (5x2)
    A = np.array([
        [1, 2, 3, 4, 5],
        [2, 1, 0, 3, 2],
        [4, 1, 2, 1, 0]
    ], dtype=float)

    B = np.array([
        [1, 2],
        [0, 1],
        [2, 3],
        [1, 0],
        [4, 2]
    ], dtype=float)

    C = np.dot(A, B)

    print("1. Умножение матриц A (3x5) и B (5x2)")
    print_matrix("Матрица A:", A)
    print_matrix("Матрица B:", B)
    print_matrix("Результат A * B:", C)
    print("-" * 50)

    # 2. Умножение матрицы (5x3) на трехмерный вектор
    M = np.array([
        [1, 2, 3],
        [0, 1, 2],
        [4, 0, 1],
        [2, 3, 1],
        [1, 1, 1]
    ], dtype=float)

    v = np.array([2, 1, 3], dtype=float)

    result_vector = np.dot(M, v)

    print("2. Умножение матрицы (5x3) на вектор")
    print_matrix("Матрица M:", M)
    print_vector("Вектор v:", v)
    print_vector("Результат M * v:", result_vector)
    print("-" * 50)

    # 3. Решение системы линейных уравнений
    A_sys = np.array([
        [2, 1, -1],
        [-3, -1, 2],
        [-2, 1, 2]
    ], dtype=float)

    b_sys = np.array([8, -11, -3], dtype=float)

    x = np.linalg.solve(A_sys, b_sys)

    print("3. Решение системы линейных уравнений")
    print_matrix("Матрица коэффициентов:", A_sys)
    print_vector("Вектор свободных членов:", b_sys)
    print_vector("Решение системы:", x)
    print("-" * 50)

    # 4. Определитель матрицы
    D = np.array([
        [3, 2, 1],
        [1, 0, 2],
        [4, 1, 1]
    ], dtype=float)

    det_D = np.linalg.det(D)

    print("4. Определитель матрицы")
    print_matrix("Матрица D:", D)
    print("Определитель det(D):")
    print(fmt(det_D))
    print()
    print("-" * 50)

    # 5. Обратная и транспонированная матрицы
    E = np.array([
        [2, 1, 1],
        [1, 3, 2],
        [1, 0, 0]
    ], dtype=float)

    E_inv = np.linalg.inv(E)
    E_T = E.T

    print("5. Обратная и транспонированная матрицы")
    print_matrix("Матрица E:", E)
    print_matrix("Обратная матрица E^(-1):", E_inv)
    print_matrix("Транспонированная матрица E^T:", E_T)
    print("-" * 50)

    # 6. Проверка равенства определителя произведению собственных значений
    F = np.array([
        [4, 1, 0, 2, 1],
        [0, 3, 1, 1, 0],
        [2, 0, 5, 1, 1],
        [1, 1, 0, 4, 2],
        [0, 2, 1, 0, 3]
    ], dtype=float)

    det_F = np.linalg.det(F)
    eigenvalues = np.linalg.eigvals(F)
    product_eigenvalues = np.prod(eigenvalues)

    print("6. Проверка: det(F) = произведению собственных значений")
    print_matrix("Матрица F (5x5):", F)

    print("Определитель det(F):")
    print(fmt(det_F))
    print()

    print_eigenvalues("Собственные значения:", eigenvalues)

    print("Произведение собственных значений:")
    if abs(product_eigenvalues.imag) < 1e-10:
        print(fmt(product_eigenvalues.real))
    else:
        print(f"{fmt(product_eigenvalues.real)} {'+' if product_eigenvalues.imag >= 0 else '-'} {fmt(abs(product_eigenvalues.imag))}i")
    print()

    print("Проверка близости значений:")
    print(np.isclose(det_F, product_eigenvalues))
    print()

    difference = abs(det_F - product_eigenvalues)
    print("Разность:")
    print(fmt(difference))
    print()
