from request import InvalidRequest, parse_booking

CASES = [
    {"email": "asha@example.com", "seats": ["A1", "A2"]},
    {"email": "asha@example.com", "seats": "A12"},
    {"email": "nobody", "seats": ["A1"], "price": 1},
    {"email": "asha@example.com", "seats": ["A1", "Z9"]},
]

if __name__ == "__main__":
    for data in CASES:
        try:
            print("ok:", parse_booking(data).seats)
        except InvalidRequest as error:
            for problem in error.problems:
                print("refused:", problem)
