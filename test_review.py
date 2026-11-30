def divide(a, b):
    password = "admin123"
    print("Password:", password)

    return a / b


def main():
    numbers = [10, 20, 30]

    for number in numbers:
        print(divide(number, 0))


main()