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
from kinetic.medical import (
    classifyDaysLeft,
    getOwnMedicalStatus,
    listClubMedical,
    setMedicalExpiry,
)
from kinetic.models import hasPermission, roleLabels, trainingTypeLabels
from kinetic.trainings import (
    createTraining,
    deleteTraining,
    listRecentTrainings,
    listUpcomingTrainings,
)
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


def printAttendanceSheet(training, sheetRows):
    print(describeTraining(training))
    tableRows = []
    rowColors = []
    for number, row in enumerate(sheetRows, start=1):
        if not row["is_recorded"]:
            presenceText, color = "[ ] nincs rögzítve", "gray"
        elif row["is_present"]:
            presenceText, color = "[x] jelen", "green"
        else:
            presenceText, color = "[ ] hiányzik", "red"
        tableRows.append([number, row["name"], presenceText])
        rowColors.append(color)
    printTable(["#", "Név", "Jelenlét"], tableRows, rowColors)


def toggleFromAnswer(connection, membership, training, sheetRows, answer):
    rowNumbers = []
    for part in answer.split(","):
        cleanText = part.strip()
        if not cleanText.isdecimal() or not 1 <= int(cleanText) <= len(sheetRows):
            printError(f"Érvénytelen sorszám: {cleanText}")
            return
        if int(cleanText) not in rowNumbers:
            rowNumbers.append(int(cleanText))
    for rowNumber in rowNumbers:
        row = sheetRows[rowNumber - 1]
        newPresence = not row["is_present"]
        setPresence(connection, membership, training.id, row["membership_id"], newPresence)


def editAttendanceSheet(connection, membership, training):
    while True:
        sheetRows = getAttendanceSheet(connection, membership, training.id)
        printAttendanceSheet(training, sheetRows)
        answer = askText("Sorszámok a jelenlét átváltásához (pl. 1,3), 0 = kész: ")
        if answer == "0":
            return sheetRows
        toggleFromAnswer(connection, membership, training, sheetRows, answer)


def handleAttendance(connection, membership):
    printHeader("Jelenléti ív")
    print("Válaszd ki az edzést:")
    training = chooseFromList(listRecentTrainings(connection, membership), describeTraining)
    if training is None:
        return
    sheetRows = editAttendanceSheet(connection, membership, training)
    hasUnrecorded = any(not row["is_recorded"] for row in sheetRows)
    if hasUnrecorded and askYesNo("A nem rögzítetteket hiányzóként mentsem? (i/n)"):
        savedCount = markUnrecordedAbsent(connection, membership, training.id)
        printSuccess(f"{savedCount} fő hiányzóként rögzítve.")
    sheetRows = getAttendanceSheet(connection, membership, training.id)
    presentCount = 0
    for row in sheetRows:
        if row["is_present"]:
            presentCount += 1
    print(f"Jelen: {presentCount} / {len(sheetRows)} fő")


def handleClubStats(connection, membership):
    printHeader("Jelenléti statisztika")
    tableRows = []
    for row in getClubAttendanceStats(connection, membership):
        percentText = "–"
        if row["present_percent"] is not None:
            percentText = f"{row['present_percent']:.1f}"
        tableRows.append([row["name"], row["recorded_count"], row["present_count"], percentText])
    printTable(["Név", "Rögzített", "Jelen", "Arány (%)"], tableRows)


def printMedicalList(connection, membership):
    tableRows = []
    rowColors = []
    for row in listClubMedical(connection, membership):
        color, label = classifyDaysLeft(row["days_left"])
        expiryText = row["medical_expiry"] or "–"
        tableRows.append([row["name"], expiryText, label])
        rowColors.append(color)
    printTable(["Név", "Lejárat", "Állapot"], tableRows, rowColors)
    redPart = colorText("piros: lejárt / 14 napon belül", "red")
    yellowPart = colorText("sárga: 30 napon belül", "yellow")
    greenPart = colorText("zöld: rendben", "green")
    print(f"{redPart}, {yellowPart}, {greenPart}")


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


def handleInvite(connection, membership):
    printHeader("Meghívókód generálása")
    answer = askText(f"Érvényesség napokban (Enter = {inviteDefaultValidDays}): ", allowEmpty=True)
    validDays = inviteDefaultValidDays
    if answer != "":
        if not answer.isdecimal():
            raise AppError("Az érvényesség 1–30 nap lehet.")
        validDays = int(answer)
    code, expiresAt = createInvitation(connection, membership, validDays)
    printSuccess(f"Meghívókód: {code} (érvényes: {expiresAt[:16]}-ig)")


def handleRequests(connection, membership):
    printHeader("Csatlakozási kérelmek")
    pendingRequests = listPendingRequests(connection, membership)
    request = chooseFromList(pendingRequests, lambda row: f"{row['name']} ({row['email']})")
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


def handleChangeRole(connection, membership):
    printHeader("Szerepkör módosítása")
    members = listMembers(connection, membership)
    target = chooseFromList(members, lambda row: f"{row['name']} – {roleLabels[row['role']]}")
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


def runClubMenu(connection, user, membership):
    club = getClub(connection, membership.clubId)
    while True:
        # Újraolvassuk a tagságot, mert a szerepkör menet közben változhat (pl. saját lefokozás).
        membership = getMembership(connection, membership.id)
        availableItems = []
        for label, permission, handler in clubMenuItems:
            if hasPermission(membership, permission):
                availableItems.append((label, handler))
        if not availableItems:
            return
        printHeader(f"{club.name} ({club.sport}) – {membership.roleLabel}")
        labels = [label for label, handler in availableItems]
        choice = askMenuChoice(labels)
        if choice == 0:
            return
        selectedHandler = availableItems[choice - 1][1]
        try:
            selectedHandler(connection, membership)
        except AppError as error:
            printError(str(error))
        waitForEnter()
