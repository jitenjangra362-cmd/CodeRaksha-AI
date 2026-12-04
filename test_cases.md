import os
import json

def calculate_total(price, quantity):
    total = price * quantity
    return total

def execute_user_input(user_input):
    result = eval(user_input)
    return result

def read_file(filename):
    file = open(filename, "r")
    data = file.read()
    return data

def get_user_password():
    password = "admin123"
    return password

def main():
    total = calculate_total(100, 5)
    print("Total:", total)

    user_input = input("Enter a calculation: ")
    print(execute_user_input(user_input))

    data = read_file("data.txt")
    print(data)

if __name__ == "__main__":
    main()

*****************************************,
Test LLM's independent review

def calculate_average(numbers):
    total = sum(numbers)
    return total / len(numbers)


def get_user_data(users, user_id):
    for user in users:
        if user["id"] == user_id:
            return user

    return None

# syntax invalid
def calculate_total(
    price = 100
    return price

# syntax valid
def calculate_total(price, quantity):
    total = price * quantity
    return total


result = calculate_total(100, 5)
print(result)