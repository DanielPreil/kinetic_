from kinetic.clubs import findClubAthlete
from kinetic.models import requirePermission
from kinetic.trainings import findClubTraining


def getAttendanceSheet(connection, membership, trainingId):
    requirePermission(membership, "takeAttendance")
    training = findClubTraining(connection, membership.clubId, trainingId)
    query = """
        SELECT memberships.id AS membership_id, users.name,
               COALESCE(attendance.is_present, 0) AS is_present,
               attendance.id IS NOT NULL AS is_recorded
        FROM memberships
        JOIN users ON users.id = memberships.user_id
        LEFT JOIN attendance
               ON attendance.membership_id = memberships.id AND attendance.training_id = ?
        WHERE memberships.club_id = ? AND memberships.status = 'active' AND memberships.role = 'member'
        ORDER BY users.name
    """
    return connection.execute(query, (training.id, membership.clubId)).fetchall()


def setPresence(connection, membership, trainingId, targetMembershipId, isPresent):
    requirePermission(membership, "takeAttendance")
    training = findClubTraining(connection, membership.clubId, trainingId)
    target = findClubAthlete(connection, membership.clubId, targetMembershipId)
    query = """
        INSERT INTO attendance (training_id, membership_id, is_present) VALUES (?, ?, ?)
        ON CONFLICT (training_id, membership_id) DO UPDATE SET is_present = excluded.is_present
    """
    with connection:
        connection.execute(query, (training.id, target.id, int(isPresent)))


def markUnrecordedAbsent(connection, membership, trainingId):
    requirePermission(membership, "takeAttendance")
    sheetRows = getAttendanceSheet(connection, membership, trainingId)
    newRows = []
    for row in sheetRows:
        if not row["is_recorded"]:
            newRows.append((trainingId, row["membership_id"]))
    query = """
        INSERT INTO attendance (training_id, membership_id, is_present)
        VALUES (?, ?, 0)
    """
    with connection:
        connection.executemany(query, newRows)
    return len(newRows)


def getClubAttendanceStats(connection, membership):
    requirePermission(membership, "viewClubStats")
    query = """
        SELECT users.name,
               COUNT(attendance.id) AS recorded_count,
               COALESCE(SUM(attendance.is_present), 0) AS present_count,
               ROUND(100.0 * SUM(attendance.is_present) / COUNT(attendance.id), 1) AS present_percent
        FROM memberships
        JOIN users ON users.id = memberships.user_id
        LEFT JOIN attendance ON attendance.membership_id = memberships.id
        WHERE memberships.club_id = ? AND memberships.status = 'active' AND memberships.role = 'member'
        GROUP BY memberships.id, users.name
        ORDER BY present_percent DESC, users.name
    """
    return connection.execute(query, (membership.clubId,)).fetchall()


def getOwnAttendanceSummary(connection, membership):
    requirePermission(membership, "viewOwnStats")
    query = """
        SELECT COUNT(id) AS recorded_count,
               COALESCE(SUM(is_present), 0) AS present_count
        FROM attendance
        WHERE membership_id = ?
    """
    row = connection.execute(query, (membership.id,)).fetchone()
    return row["recorded_count"], row["present_count"]
