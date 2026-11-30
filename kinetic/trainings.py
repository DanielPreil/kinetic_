from datetime import datetime

from kinetic.models import Training, requirePermission, trainingTypeLabels
from kinetic.validation import AppError, parseDateTime, validateText


def currentTimeText():
    return datetime.now().isoformat(sep=" ", timespec="seconds")


def createTraining(connection, membership, startText, location, trainingType, description):
    requirePermission(membership, "manageTrainings")
    startTime = parseDateTime(startText)
    if startTime <= datetime.now():
        raise AppError("Az edzés időpontja a jövőben legyen.")
    cleanLocation = validateText(location, "helyszín")
    if trainingType not in trainingTypeLabels:
        raise AppError("Ismeretlen edzéstípus.")
    cleanDescription = description.strip()
    if cleanDescription == "":
        cleanDescription = None
    startTimeText = startTime.isoformat(sep=" ", timespec="seconds")
    query = """
        INSERT INTO trainings (club_id, start_time, location, type, description)
        VALUES (?, ?, ?, ?, ?)
    """
    with connection:
        connection.execute(query, (membership.clubId, startTimeText, cleanLocation, trainingType, cleanDescription))


def listUpcomingTrainings(connection, membership):
    requirePermission(membership, "viewTrainings")
    query = """
        SELECT id, club_id, start_time, location, type, description
        FROM trainings
        WHERE club_id = ? AND start_time >= ?
        ORDER BY start_time
        LIMIT 10
    """
    rows = connection.execute(query, (membership.clubId, currentTimeText())).fetchall()
    return [Training.fromRow(row) for row in rows]


def listRecentTrainings(connection, membership):
    requirePermission(membership, "takeAttendance")
    query = """
        SELECT id, club_id, start_time, location, type, description
        FROM trainings
        WHERE club_id = ?
        ORDER BY start_time DESC
        LIMIT 15
    """
    rows = connection.execute(query, (membership.clubId,)).fetchall()
    return [Training.fromRow(row) for row in rows]


def findClubTraining(connection, clubId, trainingId):
    query = """
        SELECT id, club_id, start_time, location, type, description
        FROM trainings
        WHERE id = ? AND club_id = ?
    """
    row = connection.execute(query, (trainingId, clubId)).fetchone()
    if row is None:
        raise AppError("Nincs ilyen edzés.")
    return Training.fromRow(row)


def deleteTraining(connection, membership, trainingId):
    requirePermission(membership, "manageTrainings")
    training = findClubTraining(connection, membership.clubId, trainingId)
    query = """
        DELETE FROM trainings
        WHERE id = ?
    """
    with connection:
        connection.execute(query, (training.id,))
