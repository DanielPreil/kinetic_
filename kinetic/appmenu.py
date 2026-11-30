from kinetic.clubmenu import runClubMenu
from kinetic.clubs import createClub, getMembership, listUserClubs
from kinetic.console import (
    askMenuChoice,
    askNumber,
    askPassword,
    askText,
    printError,
    printHeader,
    printSuccess,
    printTable,
    printWarning,
)
from kinetic.invitations import joinWithCode
from kinetic.models import roleLabels, statusLabels
from kinetic.users import getMedicalWarnings, loginUser, registerUser
from kinetic.validation import AppError


def describeMedicalWarning(warning):
    clubName = warning["club_name"]
    daysLeft = warning["days_left"]
    if daysLeft < 0:
        return f"{clubName}: a sportorvosi engedélyed LEJÁRT {-daysLeft} napja."
    if daysLeft == 0:
        return f"{clubName}: a sportorvosi engedélyed ma lejár."
    return f"{clubName}: a sportorvosi engedélyed {daysLeft} nap múlva lejár."


def printMedicalWarnings(connection, user):
    for warning in getMedicalWarnings(connection, user.id):
        printWarning(describeMedicalWarning(warning))


def handleLogin(connection):
    printHeader("Bejelentkezés")
    email = askText("E-mail-cím: ")
    password = askPassword("Jelszó: ")
    user = loginUser(connection, email, password)
    if user is None:
        printError("Hibás e-mail-cím vagy jelszó.")
        return
    printSuccess(f"Üdv, {user.name}!")
    printMedicalWarnings(connection, user)
    runMainMenu(connection, user)


def handleRegistration(connection):
    printHeader("Regisztráció")
    name = askText("Név: ")
    email = askText("E-mail-cím: ")
    password = askPassword("Jelszó: ")
    passwordAgain = askPassword("Jelszó újra: ")
    birthDateText = askText("Születési dátum (ÉÉÉÉ-HH-NN): ")
    try:
        user = registerUser(connection, name, email, password, passwordAgain, birthDateText)
    except AppError as error:
        printError(str(error))
        return
    printSuccess(f"Sikeres regisztráció, {user.name}! Most már bejelentkezhetsz.")


def buildClubTableRows(clubRows):
    tableRows = []
    for number, row in enumerate(clubRows, start=1):
        roleLabel = roleLabels[row["role"]]
        statusLabel = statusLabels[row["status"]]
        tableRows.append([number, row["club_name"], row["sport"], roleLabel, statusLabel])
    return tableRows


def handleMyClubs(connection, user):
    printHeader("Szakosztályaim")
    clubRows = listUserClubs(connection, user.id)
    printTable(["#", "Szakosztály", "Sportág", "Szerepköröm", "Státusz"], buildClubTableRows(clubRows))
    if not clubRows:
        return
    choice = askNumber("Szakosztály sorszáma (0 = vissza): ", 0, len(clubRows))
    if choice == 0:
        return
    selectedRow = clubRows[choice - 1]
    if selectedRow["status"] == "pending":
        printWarning("A csatlakozási kérelmed még elbírálásra vár.")
        return
    membership = getMembership(connection, selectedRow["membership_id"])
    runClubMenu(connection, user, membership)


def handleCreateClub(connection, user):
    printHeader("Új szakosztály létrehozása")
    name = askText("Szakosztály neve: ")
    sport = askText("Sportág: ")
    try:
        club = createClub(connection, user, name, sport)
    except AppError as error:
        printError(str(error))
        return
    printSuccess(f"Létrejött: {club.name}. Te vagy a szakosztály vezetője.")


def handleJoinWithCode(connection, user):
    printHeader("Csatlakozás meghívókóddal")
    code = askText("Meghívókód: ")
    try:
        clubName = joinWithCode(connection, user, code)
    except AppError as error:
        printError(str(error))
        return
    printSuccess(f"Csatlakozási kérelem elküldve: {clubName}. A vezető vagy az edző hagyja jóvá.")


def runMainMenu(connection, user):
    options = ["Szakosztályaim", "Új szakosztály létrehozása", "Csatlakozás meghívókóddal"]
    handlers = [handleMyClubs, handleCreateClub, handleJoinWithCode]
    while True:
        printHeader(f"Főmenü – {user.name}")
        choice = askMenuChoice(options, "Kijelentkezés")
        if choice == 0:
            return
        handlers[choice - 1](connection, user)


def runApp(connection):
    options = ["Bejelentkezés", "Regisztráció"]
    handlers = [handleLogin, handleRegistration]
    while True:
        printHeader("KINETIC – sportszakosztály-kezelő")
        choice = askMenuChoice(options, "Kilépés")
        if choice == 0:
            print("Viszlát!")
            return
        handlers[choice - 1](connection)
