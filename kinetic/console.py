import getpass
import os

colorCodes = {
    "red": "\033[31m",
    "yellow": "\033[33m",
    "green": "\033[32m",
    "gray": "\033[90m",
    "cyan": "\033[36m",
}
resetCode = "\033[0m"


def enableColors():
    # Windows-on ez a hívás kapcsolja be az ANSI színkódok értelmezését a konzolban.
    if os.name == "nt":
        os.system("")


def colorText(text, color):
    return f"{colorCodes[color]}{text}{resetCode}"


def printHeader(title):
    print()
    print(colorText(f"=== {title} ===", "cyan"))


def printSuccess(message):
    print(colorText(message, "green"))


def printError(message):
    print(colorText(message, "red"))


def printWarning(message):
    print(colorText(message, "yellow"))


def updateColumnWidths(columnWidths, cells):
    for columnIndex, cell in enumerate(cells):
        columnWidths[columnIndex] = max(columnWidths[columnIndex], len(str(cell)))


def calculateColumnWidths(headers, rows):
    columnWidths = [len(header) for header in headers]
    for row in rows:
        updateColumnWidths(columnWidths, row)
    return columnWidths


def formatTableRow(cells, columnWidths):
    paddedCells = []
    for cell, width in zip(cells, columnWidths):
        paddedCells.append(str(cell).ljust(width))
    return "  ".join(paddedCells)


def printTable(headers, rows, rowColors=None):
    if not rows:
        print("(nincs megjeleníthető adat)")
        return
    columnWidths = calculateColumnWidths(headers, rows)
    headerLine = formatTableRow(headers, columnWidths)
    print(headerLine)
    print("-" * len(headerLine))
    for rowIndex, row in enumerate(rows):
        line = formatTableRow(row, columnWidths)
        if rowColors is not None:
            line = colorText(line, rowColors[rowIndex])
        print(line)


def askText(prompt, allowEmpty=False):
    while True:
        answer = input(prompt).strip()
        if answer != "" or allowEmpty:
            return answer
        printError("Ez a mező nem lehet üres.")


def askPassword(prompt):
    return getpass.getpass(prompt)


def parseWholeNumber(text):
    try:
        return int(text)
    except ValueError:
        return None


def askNumber(prompt, minimum, maximum):
    while True:
        number = parseWholeNumber(input(prompt).strip())
        if number is not None and minimum <= number <= maximum:
            return number
        printError(f"Adj meg egy egész számot {minimum} és {maximum} között.")


def askMenuChoice(options, backLabel="Vissza"):
    for number, option in enumerate(options, start=1):
        print(f"{number}) {option}")
    print(f"0) {backLabel}")
    return askNumber("Választás: ", 0, len(options))


def chooseFromList(items, describeItem):
    if not items:
        print("(nincs megjeleníthető adat)")
        return None
    for number, item in enumerate(items, start=1):
        print(f"{number}) {describeItem(item)}")
    print("0) Vissza")
    choice = askNumber("Választás: ", 0, len(items))
    if choice == 0:
        return None
    return items[choice - 1]


def askYesNo(prompt):
    while True:
        answer = input(f"{prompt} ").strip().lower()
        if answer == "i":
            return True
        if answer == "n":
            return False
        printError("Kérlek, i vagy n betűvel válaszolj.")


def waitForEnter():
    input("Nyomj Entert a folytatáshoz...")
