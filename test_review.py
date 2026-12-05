def divide(a, b):
    return a / b


def get_user(users, user_id):
    for user in users:
        if user["id"] == user_id:
            return user

    return None


def calculate_total(price, quantity):
    total = price * quantity
    return total


print(divide(10, 0))
print(get_user([], 100))
print(calculate_total(-100, 5))