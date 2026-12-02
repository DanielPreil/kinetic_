def print_header(title):
    print()
    print("=== " + title + " ===")


def ask_number(prompt, minimum, maximum):
    while True:
        try:
            number = int(input(prompt))
        except ValueError:
            number = -1
        if number >= minimum and number <= maximum:
            return number
        print(f"Adj meg egy egész számot {minimum} és {maximum} között.")


def ask_menu_choice(options, back_label="Vissza"):
    for i in range(len(options)):
        print(f"{i + 1}) {options[i]}")
    print(f"0) {back_label}")
    return ask_number("Választás: ", 0, len(options))
