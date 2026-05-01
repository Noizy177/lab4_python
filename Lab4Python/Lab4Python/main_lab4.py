from task1_mp3 import run_task1
from task2_library_sqlite import run_task2
from task3_library_sqlalchemy import run_task3
from task4_library_mongodb import run_task4
from task5_downloader import run_task5
from task6_numpy import run_task6
from task7_sympy import run_task7
from task8_pandas import run_task8

def main():
    while True:
        print()
        print("Лабораторная работа №4")
        print("1 - Задание 1")
        print("2 - Задание 2")
        print("3 - Задание 3")
        print("4 - Задание 4")
        print("5 - Задание 5")
        print("6 - Задание 6")
        print("7 - Задание 7")
        print("8 - Задание 8")
        print("0 - Выход")

        choice = input("Введите номер задания: ")

        if choice == "1":
            run_task1()
        elif choice == "2":
            run_task2()
        elif choice == "3":
            run_task3()
        elif choice == "4":
            run_task4()
        elif choice == "5":
            run_task5()
        elif choice == "6":
            run_task6()
        elif choice == "7":
            run_task7()
        elif choice == "8":
            run_task8()
        elif choice == "0":
            print("Программа завершена")
            break
        else:
            print("Неправильный ввод")


if __name__ == "__main__":
    main()