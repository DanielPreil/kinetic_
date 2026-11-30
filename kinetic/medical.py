from datetime import date

from kinetic.clubs import findClubAthlete
from kinetic.models import requirePermission
from kinetic.validation import parseDate

medicalWarningDays = 30
medicalCriticalDays = 14


def classifyDaysLeft(daysLeft):
    if daysLeft is None:
        return ("gray", "nincs megadva")
    if daysLeft < 0:
        return ("red", f"LEJÁRT ({-daysLeft} napja)")
    if daysLeft <= medicalCriticalDays:
        return ("red", f"{daysLeft} nap van hátra")
    if daysLeft <= medicalWarningDays:
        return ("yellow", f"{daysLeft} nap van hátra")
    return ("green", f"rendben ({daysLeft} nap van hátra)")


def listClubMedical(connection, membership):
    requirePermission(membership, "manageMedical")
    today = date.today().isoformat()
    query = """
        SELECT memberships.id AS membership_id, users.name, memberships.medical_expiry,
               CAST(julianday(memberships.medical_expiry) - julianday(?) AS INTEGER) AS days_left
        FROM memberships
        JOIN users ON users.id = memberships.user_id
        WHERE memberships.club_id = ? AND memberships.status = 'active' AND memberships.role = 'member'
        ORDER BY memberships.medical_expiry IS NULL, days_left, users.name
    """
    return connection.execute(query, (today, membership.clubId)).fetchall()


def setMedicalExpiry(connection, membership, targetMembershipId, dateText):
    requirePermission(membership, "manageMedical")
    target = findClubAthlete(connection, membership.clubId, targetMembershipId)
    expiryText = None
    if dateText.strip() != "":
        expiryText = parseDate(dateText).isoformat()
    query = """
        UPDATE memberships
        SET medical_expiry = ?
        WHERE id = ?
    """
    with connection:
        connection.execute(query, (expiryText, target.id))


def getOwnMedicalStatus(membership):
    requirePermission(membership, "viewOwnMedical")
    if membership.medicalExpiry is None:
        return classifyDaysLeft(None)
    expiryDate = date.fromisoformat(membership.medicalExpiry)
    daysLeft = (expiryDate - date.today()).days
    return classifyDaysLeft(daysLeft)
