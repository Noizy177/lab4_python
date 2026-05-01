import sympy as sp
import numpy as np
import matplotlib.pyplot as plt


def fmt(value):
    text = str(value)
    return text


def run_task7():
    print()
    print("Задание 7. SymPy")
    print()

    # 1. Функция одной переменной
    x = sp.symbols("x")
    f = x**3 - 3*x**2 + 2*x + 1

    derivative = sp.diff(f, x)
    integral = sp.integrate(f, x)

    print("1. Выбранная функция:")
    print("f(x) =", f)
    print()

    print("Производная:")
    print("f'(x) =", derivative)
    print()

    print("Неопределенный интеграл:")
    print("∫f(x)dx =", integral, "+ C")
    print()

    # 2. Графический вид функции, производной и интеграла
    x_values = np.linspace(-2, 4, 400)

    f_l = sp.lambdify(x, f, "numpy")
    d_l = sp.lambdify(x, derivative, "numpy")
    i_l = sp.lambdify(x, integral, "numpy")

    y_f = f_l(x_values)
    y_d = d_l(x_values)
    y_i = i_l(x_values)

    plt.figure(figsize=(10, 6))
    plt.plot(x_values, y_f, label="f(x)")
    plt.plot(x_values, y_d, label="f'(x)")
    plt.plot(x_values, y_i, label="Integral F(x)")
    plt.axhline(0)
    plt.axvline(0)
    plt.title("Функция, производная и интеграл")
    plt.xlabel("x")
    plt.ylabel("y")
    plt.legend()
    plt.grid(True)
    plt.show()

    # 3. Решение нелинейного уравнения
    nonlinear_eq = x**3 - x - 2
    nonlinear_solution = sp.nsolve(nonlinear_eq, 1.5)

    print("2. Нелинейное уравнение:")
    print("x^3 - x - 2 = 0")
    print("Решение:")
    print(nonlinear_solution)
    print()

    # 4. Решение системы нелинейных уравнений
    y = sp.symbols("y")

    eq1 = x**2 + y**2 - 5
    eq2 = x - y - 1

    system_solution = sp.nsolve((eq1, eq2), (x, y), (2, 1))

    print("3. Система нелинейных уравнений:")
    print("x^2 + y^2 - 5 = 0")
    print("x - y - 1 = 0")
    print("Решение системы:")
    print("x =", system_solution[0])
    print("y =", system_solution[1])
    print()
