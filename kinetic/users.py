import sqlite3
from datetime import date

from kinetic.medical import medicalWarningDays
from kinetic.models import User
from kinetic.security import hashPassword, verifyPassword
from kinetic.validation import (
    AppError,
    validateBirthDate,
    validateEmail,
    validateName,
    validatePassword,
)


def registerUser(connection, name, email, password, passwordAgain, birthDateText):
    cleanName = validateName(name)
    cleanEmail = validateEmail(email)
    validatePassword(password)
    if password != passwordAgain:
        raise AppError("A két jelszó nem egyezik.")
    birthDate = validateBirthDate(birthDateText).isoformat()
    query = """
        INSERT INTO users (name, email, password_hash, birth_date)
        VALUES (?, ?, ?, ?)
    """
    try:
        with connection:
            cursor = connection.execute(query, (cleanName, cleanEmail, hashPassword(password), birthDate))
    except sqlite3.IntegrityError:
        raise AppError("Ez az e-mail-cím már foglalt.") from None
    return User(id=cursor.lastrowid, name=cleanName, email=cleanEmail, birthDate=birthDate)


def passwordMatches(password, storedHash):
    try:
        return verifyPassword(password, storedHash)
    except ValueError:
        return False


def loginUser(connection, email, password):
    query = """
        SELECT id, name, email, birth_date, password_hash
        FROM users
        WHERE email = ?
    """
    row = connection.execute(query, (email.strip(),)).fetchone()
    if row is None:
        return None
    if not passwordMatches(password, row["password_hash"]):
        return None
    return User.fromRow(row)


def getMedicalWarnings(connection, userId):
    today = date.today().isoformat()
    query = """
        SELECT clubs.name AS club_name, memberships.medical_expiry,
               CAST(julianday(memberships.medical_expiry) - julianday(?) AS INTEGER) AS days_left
        FROM memberships
        JOIN clubs ON clubs.id = memberships.club_id
        WHERE memberships.user_id = ? AND memberships.status = 'active'
          AND memberships.medical_expiry IS NOT NULL
          AND julianday(memberships.medical_expiry) - julianday(?) <= ?
        ORDER BY days_left
    """
    return connection.execute(query, (today, userId, today, medicalWarningDays)).fetchall()
