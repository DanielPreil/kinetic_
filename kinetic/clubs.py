import sqlite3

from kinetic.models import Club, Membership, requirePermission, roleLabels
from kinetic.validation import AppError, validateText


def createClub(connection, user, name, sport):
    cleanName = validateText(name, "szakosztálynév")
    cleanSport = validateText(sport, "sportág")
    clubQuery = """
        INSERT INTO clubs (name, sport, created_by)
        VALUES (?, ?, ?)
    """
    membershipQuery = """
        INSERT INTO memberships (user_id, club_id, role, status)
        VALUES (?, ?, 'leader', 'active')
    """
    try:
        with connection:
            cursor = connection.execute(clubQuery, (cleanName, cleanSport, user.id))
            connection.execute(membershipQuery, (user.id, cursor.lastrowid))
    except sqlite3.IntegrityError:
        raise AppError("Ilyen nevű és sportágú szakosztály már létezik.") from None
    return Club(id=cursor.lastrowid, name=cleanName, sport=cleanSport, createdBy=user.id)


def listUserClubs(connection, userId):
    query = """
        SELECT memberships.id AS membership_id, clubs.name AS club_name, clubs.sport,
               memberships.role, memberships.status
        FROM memberships
        JOIN clubs ON clubs.id = memberships.club_id
        WHERE memberships.user_id = ? AND memberships.status IN ('active', 'pending')
        ORDER BY clubs.name
    """
    return connection.execute(query, (userId,)).fetchall()


def getMembership(connection, membershipId):
    query = """
        SELECT id, user_id, club_id, role, status, medical_expiry
        FROM memberships
        WHERE id = ?
    """
    row = connection.execute(query, (membershipId,)).fetchone()
    if row is None:
        return None
    return Membership.fromRow(row)


def getClub(connection, clubId):
    query = """
        SELECT id, name, sport, created_by
        FROM clubs
        WHERE id = ?
    """
    row = connection.execute(query, (clubId,)).fetchone()
    return Club.fromRow(row)


def findClubMember(connection, clubId, membershipId):
    membership = getMembership(connection, membershipId)
    if membership is None or membership.clubId != clubId:
        raise AppError("Nincs ilyen tag ebben a szakosztályban.")
    return membership


def findClubAthlete(connection, clubId, membershipId):
    membership = findClubMember(connection, clubId, membershipId)
    if not membership.isActive or membership.role != "member":
        raise AppError("Nincs ilyen sportoló ebben a szakosztályban.")
    return membership


def listMembers(connection, membership):
    requirePermission(membership, "viewMembers")
    query = """
        SELECT memberships.id AS membership_id, users.name, users.email, memberships.role
        FROM memberships
        JOIN users ON users.id = memberships.user_id
        WHERE memberships.club_id = ? AND memberships.status = 'active'
        ORDER BY CASE memberships.role WHEN 'leader' THEN 0 WHEN 'coach' THEN 1 ELSE 2 END, users.name
    """
    return connection.execute(query, (membership.clubId,)).fetchall()


def countActiveLeaders(connection, clubId):
    query = """
        SELECT COUNT(*)
        FROM memberships
        WHERE club_id = ? AND role = 'leader' AND status = 'active'
    """
    return connection.execute(query, (clubId,)).fetchone()[0]


def removesLastLeader(connection, target, newRole):
    if target.role != "leader" or newRole == "leader":
        return False
    return countActiveLeaders(connection, target.clubId) <= 1


def changeRole(connection, membership, targetMembershipId, newRole):
    requirePermission(membership, "changeRoles")
    if newRole not in roleLabels:
        raise AppError("Ismeretlen szerepkör.")
    target = findClubMember(connection, membership.clubId, targetMembershipId)
    if not target.isActive:
        raise AppError("Csak aktív tag szerepköre módosítható.")
    if removesLastLeader(connection, target, newRole):
        raise AppError("A szakosztálynak legalább egy vezetője kell legyen.")
    query = """
        UPDATE memberships
        SET role = ?
        WHERE id = ?
    """
    with connection:
        connection.execute(query, (newRole, target.id))
