import sqlite3
from datetime import date, datetime, timedelta

from kinetic.clubs import findClubMember, getClub
from kinetic.models import Membership, requirePermission
from kinetic.security import generateInviteCode
from kinetic.validation import AppError

inviteDefaultValidDays = 7
maxCodeAttempts = 5


def insertInvitation(connection, clubId, code, expiresAt):
    query = """
        INSERT INTO invitations (club_id, code, expires_at)
        VALUES (?, ?, ?)
    """
    try:
        with connection:
            connection.execute(query, (clubId, code, expiresAt))
    except sqlite3.IntegrityError:
        return False
    return True


def createInvitation(connection, membership, validDays):
    requirePermission(membership, "createInvite")
    if not 1 <= validDays <= 30:
        raise AppError("Az érvényesség 1–30 nap lehet.")
    expiryDate = date.today() + timedelta(days=validDays)
    expiresAt = expiryDate.isoformat() + " 23:59:59"
    for _ in range(maxCodeAttempts):
        code = generateInviteCode()
        if insertInvitation(connection, membership.clubId, code, expiresAt):
            return code, expiresAt
    raise AppError("Nem sikerült egyedi meghívókódot generálni, próbáld újra.")


def findInvitation(connection, code):
    query = """
        SELECT club_id, code, expires_at
        FROM invitations
        WHERE code = ?
    """
    invitation = connection.execute(query, (code,)).fetchone()
    if invitation is None:
        raise AppError("Érvénytelen meghívókód.")
    return invitation


def ensureNotExpired(invitation):
    now = datetime.now().isoformat(sep=" ", timespec="seconds")
    if invitation["expires_at"] < now:
        raise AppError("Ez a meghívókód lejárt.")


def existingMembership(connection, userId, clubId):
    query = """
        SELECT id, user_id, club_id, role, status, medical_expiry
        FROM memberships
        WHERE user_id = ? AND club_id = ?
    """
    row = connection.execute(query, (userId, clubId)).fetchone()
    if row is None:
        return None
    return Membership.fromRow(row)


def ensureCanRequestAgain(membership):
    if membership.status == "active":
        raise AppError("Már tagja vagy ennek a szakosztálynak.")
    if membership.status == "pending":
        raise AppError("Már van függőben lévő kérelmed ebbe a szakosztályba.")


def resetToPending(connection, membershipId):
    query = """
        UPDATE memberships
        SET status = 'pending'
        WHERE id = ?
    """
    with connection:
        connection.execute(query, (membershipId,))


def insertPendingMembership(connection, userId, clubId):
    query = """
        INSERT INTO memberships (user_id, club_id, role, status)
        VALUES (?, ?, 'member', 'pending')
    """
    with connection:
        connection.execute(query, (userId, clubId))


def joinWithCode(connection, user, code):
    cleanCode = code.strip().upper()
    invitation = findInvitation(connection, cleanCode)
    ensureNotExpired(invitation)
    clubId = invitation["club_id"]
    membership = existingMembership(connection, user.id, clubId)
    if membership is None:
        insertPendingMembership(connection, user.id, clubId)
    else:
        ensureCanRequestAgain(membership)
        resetToPending(connection, membership.id)
    return getClub(connection, clubId).name


def listPendingRequests(connection, membership):
    requirePermission(membership, "reviewRequests")
    query = """
        SELECT memberships.id AS membership_id, users.name, users.email
        FROM memberships
        JOIN users ON users.id = memberships.user_id
        WHERE memberships.club_id = ? AND memberships.status = 'pending'
        ORDER BY users.name
    """
    return connection.execute(query, (membership.clubId,)).fetchall()


def reviewRequest(connection, membership, targetMembershipId, accept):
    requirePermission(membership, "reviewRequests")
    target = findClubMember(connection, membership.clubId, targetMembershipId)
    if target.status != "pending":
        raise AppError("Ez a kérelem már el lett bírálva.")
    newStatus = "active" if accept else "rejected"
    query = """
        UPDATE memberships
        SET status = ?
        WHERE id = ?
    """
    with connection:
        connection.execute(query, (newStatus, target.id))
