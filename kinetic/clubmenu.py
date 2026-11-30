from kinetic.attendance import (
    getAttendanceSheet,
    getClubAttendanceStats,
    getOwnAttendanceSummary,
    markUnrecordedAbsent,
    setPresence,
)
from kinetic.clubs import changeRole, getClub, getMembership, listMembers
from kinetic.console import (
    askMenuChoice,
    askNumber,
    askText,
    askYesNo,
    chooseFromList,
    colorText,
    printError,
    printHeader,
    printSuccess,
    printTable,
    waitForEnter,
)
from kinetic.invitations import (
    createInvitation,
    inviteDefaultValidDays,
    listPendingRequests,
    reviewRequest,
)
from kinetic.medical import classifyDaysLeft, getOwnMedicalStatus, listClubMedical, setMedicalExpiry
from kinetic.models import hasPermission, roleLabels, trainingTypeLabels
from kinetic.trainings import createTraining, deleteTraining, listRecentTrainings, listUpcomingTrainings
from kinetic.validation import AppError


def chooseLabel(title, labels):
    keys = list(labels)
    print(title)
    for number, key in enumerate(keys, start=1):
        print(f"{number}) {labels[key]}")
    choice = askNumber("Választás: ", 1, len(keys))
    return keys[choice - 1]


def describeTraining(training):
    description = training.description or "–"
    return f"{training.displayTime} – {training.typeLabel} – {training.location} – {description}"


def printUpcomingTrainings(connection, membership):
    tableRows = []
    for training in listUpcomingTrainings(connection, membership):
        description = training.description or "–"
        tableRows.append([training.displayTime, training.typeLabel, training.location, description])
    printTable(["Időpont", "Típus", "Helyszín", "Leírás"], tableRows)


def printMembersTable(connection, membership):
    tableRows = []
    for row in listMembers(connection, membership):
        tableRows.append([row["name"], row["email"], roleLabels[row["role"]]])
    printTable(["Név", "E-mail", "Szerepkör"], tableRows)


def handleUpcomingTrainings(connection, membership):
    printHeader("Közelgő edzések")
    printUpcomingTrainings(connection, membership)


def handleOwnStats(connection, membership):
    printHeader("Saját jelenléti statisztikám")
    recordedCount, presentCount = getOwnAttendanceSummary(connection, membership)
    if recordedCount == 0:
        print("Még nincs rögzített jelenléted.")
        return
    presentPercent = round(100 * presentCount / recordedCount, 1)
    print(f"Rögzített edzések: {recordedCount}, ebből jelen: {presentCount} ({presentPercent}%)")


def handleOwnMedical(connection, membership):
    printHeader("Saját sportorvosi státuszom")
    color, label = getOwnMedicalStatus(membership)
    expiryText = membership.medicalExpiry or "nincs megadva"
    print(f"Lejárat: {expiryText}")
    print(colorText(f"Állapot: {label}", color))


def handleMembers(connection, membership):
    printHeader("Tagok listája")
    printMembersTable(connection, membership)


def handleCreateTraining(connection, membership):
    printHeader("Edzés kiírása")
    print("Közelgő edzések:")
    printUpcomingTrainings(connection, membership)
    startText = askText("Időpont (ÉÉÉÉ-HH-NN ÓÓ:PP): ")
    location = askText("Helyszín: ")
    trainingType = chooseLabel("Típus:", trainingTypeLabels)
    description = askText("Leírás (Enter = nincs): ", allowEmpty=True)
    createTraining(connection, membership, startText, location, trainingType, description)
    printSuccess("Az edzés kiírva.")
    print("Közelgő edzések:")
    printUpcomingTrainings(connection, membership)


def handleDeleteTraining(connection, membership):
    printHeader("Edzés törlése")
    print("Közelgő edzések:")
    training = chooseFromList(listUpcomingTrainings(connection, membership), describeTraining)
    if training is None:
        return
    if not askYesNo("Biztosan törlöd ezt az edzést? (i/n)"):
        return
    deleteTraining(connection, membership, training.id)
    printSuccess("Az edzés törölve.")
    print("Közelgő edzések:")
    printUpcomingTrainings(connection, membership)


def describePresence(row):
    if not row["is_recorded"]:
        return "[ ] nincs rögzítve", "gray"
    if row["is_present"]:
        return "[x] jelen", "green"
    return "[ ] hiányzik", "red"


def printAttendanceSheet(training, sheetRows):
    print(describeTraining(training))
    tableRows = []
    rowColors = []
    for number, row in enumerate(sheetRows, start=1):
        presenceText, color = describePresence(row)
        tableRows.append([number, row["name"], presenceText])
        rowColors.append(color)
    printTable(["#", "Név", "Jelenlét"], tableRows, rowColors)


def parseRowNumber(text, rowCount):
    cleanText = text.strip()
    if not cleanText.isdecimal() or not 1 <= int(cleanText) <= rowCount:
        raise AppError(f"Érvénytelen sorszám: {cleanText}")
    return int(cleanText)


def parseRowNumbers(text, rowCount):
    rowNumbers = []
    for part in text.split(","):
        rowNumber = parseRowNumber(part, rowCount)
        if rowNumber not in rowNumbers:
            rowNumbers.append(rowNumber)
    return rowNumbers


def togglePresences(connection, membership, training, sheetRows, rowNumbers):
    for rowNumber in rowNumbers:
        row = sheetRows[rowNumber - 1]
        newPresence = not row["is_present"]
        setPresence(connection, membership, training.id, row["membership_id"], newPresence)


def applyToggleAnswer(connection, membership, training, sheetRows, answer):
    try:
        rowNumbers = parseRowNumbers(answer, len(sheetRows))
    except AppError as error:
        printError(str(error))
        return
    togglePresences(connection, membership, training, sheetRows, rowNumbers)


def editAttendanceSheet(connection, membership, training):
    while True:
        sheetRows = getAttendanceSheet(connection, membership, training.id)
        printAttendanceSheet(training, sheetRows)
        answer = askText("Sorszámok a jelenlét átváltásához (pl. 1,3), 0 = kész: ")
        if answer == "0":
            return sheetRows
        applyToggleAnswer(connection, membership, training, sheetRows, answer)


def saveUnrecordedIfConfirmed(connection, membership, training, sheetRows):
    hasUnrecorded = any(not row["is_recorded"] for row in sheetRows)
    if not hasUnrecorded:
        return
    if not askYesNo("A nem rögzítetteket hiányzóként mentsem? (i/n)"):
        return
    savedCount = markUnrecordedAbsent(connection, membership, training.id)
    printSuccess(f"{savedCount} fő hiányzóként rögzítve.")


def printPresentCount(connection, membership, training):
    sheetRows = getAttendanceSheet(connection, membership, training.id)
    presentCount = 0
    for row in sheetRows:
        if row["is_present"]:
            presentCount += 1
    print(f"Jelen: {presentCount} / {len(sheetRows)} fő")


def handleAttendance(connection, membership):
    printHeader("Jelenléti ív")
    print("Válaszd ki az edzést:")
    training = chooseFromList(listRecentTrainings(connection, membership), describeTraining)
    if training is None:
        return
    sheetRows = editAttendanceSheet(connection, membership, training)
    saveUnrecordedIfConfirmed(connection, membership, training, sheetRows)
    printPresentCount(connection, membership, training)


def formatPercent(percent):
    if percent is None:
        return "–"
    return f"{percent:.1f}"


def handleClubStats(connection, membership):
    printHeader("Jelenléti statisztika")
    tableRows = []
    for row in getClubAttendanceStats(connection, membership):
        percentText = formatPercent(row["present_percent"])
        tableRows.append([row["name"], row["recorded_count"], row["present_count"], percentText])
    printTable(["Név", "Rögzített", "Jelen", "Arány (%)"], tableRows)


def printMedicalLegend():
    redPart = colorText("piros: lejárt / 14 napon belül", "red")
    yellowPart = colorText("sárga: 30 napon belül", "yellow")
    greenPart = colorText("zöld: rendben", "green")
    print(f"{redPart}, {yellowPart}, {greenPart}")


def printMedicalList(connection, membership):
    tableRows = []
    rowColors = []
    for row in listClubMedical(connection, membership):
        color, label = classifyDaysLeft(row["days_left"])
        expiryText = row["medical_expiry"] or "–"
        tableRows.append([row["name"], expiryText, label])
        rowColors.append(color)
    printTable(["Név", "Lejárat", "Állapot"], tableRows, rowColors)
    printMedicalLegend()


def handleMedical(connection, membership):
    printHeader("Sportorvosi lista és lejárat rögzítése")
    printMedicalList(connection, membership)
    if not askYesNo("Módosítod valakinek a lejáratát? (i/n)"):
        return
    athlete = chooseFromList(listClubMedical(connection, membership), lambda row: row["name"])
    if athlete is None:
        return
    dateText = askText("Új lejárat (ÉÉÉÉ-HH-NN, Enter = törlés): ", allowEmpty=True)
    setMedicalExpiry(connection, membership, athlete["membership_id"], dateText)
    printSuccess(f"{athlete['name']} lejárata mentve.")
    printMedicalList(connection, membership)


def parseValidDays(text):
    if text == "":
        return inviteDefaultValidDays
    if not text.isdecimal():
        raise AppError("Az érvényesség 1–30 nap lehet.")
    return int(text)


def handleInvite(connection, membership):
    printHeader("Meghívókód generálása")
    answer = askText(f"Érvényesség napokban (Enter = {inviteDefaultValidDays}): ", allowEmpty=True)
    validDays = parseValidDays(answer)
    code, expiresAt = createInvitation(connection, membership, validDays)
    printSuccess(f"Meghívókód: {code} (érvényes: {expiresAt[:16]}-ig)")


def describeRequest(row):
    return f"{row['name']} ({row['email']})"


def handleRequests(connection, membership):
    printHeader("Csatlakozási kérelmek")
    request = chooseFromList(listPendingRequests(connection, membership), describeRequest)
    if request is None:
        return
    decision = askMenuChoice(["Elfogad", "Elutasít"])
    if decision == 0:
        return
    accept = decision == 1
    reviewRequest(connection, membership, request["membership_id"], accept)
    if accept:
        printSuccess(f"{request['name']} kérelme elfogadva.")
    else:
        printSuccess(f"{request['name']} kérelme elutasítva.")
    print("Frissített taglista:")
    printMembersTable(connection, membership)


def describeMember(row):
    return f"{row['name']} – {roleLabels[row['role']]}"


def handleChangeRole(connection, membership):
    printHeader("Szerepkör módosítása")
    target = chooseFromList(listMembers(connection, membership), describeMember)
    if target is None:
        return
    newRole = chooseLabel("Új szerepkör:", roleLabels)
    changeRole(connection, membership, target["membership_id"], newRole)
    printSuccess(f"{target['name']} új szerepköre: {roleLabels[newRole]}.")
    print("Frissített taglista:")
    printMembersTable(connection, membership)


clubMenuItems = [
    ("Közelgő edzések", "viewTrainings", handleUpcomingTrainings),
    ("Saját jelenléti statisztikám", "viewOwnStats", handleOwnStats),
    ("Saját sportorvosi státuszom", "viewOwnMedical", handleOwnMedical),
    ("Tagok listája", "viewMembers", handleMembers),
    ("Edzés kiírása", "manageTrainings", handleCreateTraining),
    ("Edzés törlése", "manageTrainings", handleDeleteTraining),
    ("Jelenléti ív", "takeAttendance", handleAttendance),
    ("Jelenléti statisztika", "viewClubStats", handleClubStats),
    ("Sportorvosi lista és lejárat rögzítése", "manageMedical", handleMedical),
    ("Meghívókód generálása", "createInvite", handleInvite),
    ("Csatlakozási kérelmek", "reviewRequests", handleRequests),
    ("Szerepkör módosítása", "changeRoles", handleChangeRole),
]


def listAvailableItems(membership):
    availableItems = []
    for label, permission, handler in clubMenuItems:
        if hasPermission(membership, permission):
            availableItems.append((label, handler))
    return availableItems


def runMenuHandler(handler, connection, membership):
    try:
        handler(connection, membership)
    except AppError as error:
        printError(str(error))
    waitForEnter()


def runClubMenu(connection, user, membership):
    club = getClub(connection, membership.clubId)
    while True:
        # Újraolvassuk a tagságot, mert a szerepkör menet közben változhat (pl. saját lefokozás).
        membership = getMembership(connection, membership.id)
        availableItems = listAvailableItems(membership)
        if not availableItems:
            return
        printHeader(f"{club.name} ({club.sport}) – {membership.roleLabel}")
        labels = [label for label, handler in availableItems]
        choice = askMenuChoice(labels)
        if choice == 0:
            return
        runMenuHandler(availableItems[choice - 1][1], connection, membership)
