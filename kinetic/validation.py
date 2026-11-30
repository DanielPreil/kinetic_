import re
from datetime import date, datetime

emailPattern = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
datePattern = re.compile(r"^\d{4}-\d{2}-\d{2}$")
dateTimePattern = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")
minimumAge = 16


class AppError(Exception):
    pass


def validateName(name):
    cleanName = name.strip()
    if not 2 <= len(cleanName) <= 100:
        raise AppError("A név 2–100 karakter hosszú legyen.")
    return cleanName


def validateEmail(email):
    cleanEmail = email.strip().lower()
    if not emailPattern.match(cleanEmail):
        raise AppError("Érvénytelen e-mail-cím.")
    return cleanEmail


def validatePassword(password):
    hasLetter = any(character.isalpha() for character in password)
    hasDigit = any(character.isdigit() for character in password)
    if len(password) < 8 or not hasLetter or not hasDigit:
        raise AppError("A jelszó legalább 8 karakter legyen, és tartalmazzon betűt és számot is.")
    return password


def parseDate(text):
    cleanText = text.strip()
    errorMessage = "Érvénytelen dátum. Formátum: ÉÉÉÉ-HH-NN."
    if not datePattern.match(cleanText):
        raise AppError(errorMessage)
    try:
        return datetime.strptime(cleanText, "%Y-%m-%d").date()
    except ValueError:
        raise AppError(errorMessage) from None


def parseDateTime(text):
    cleanText = text.strip()
    errorMessage = "Érvénytelen időpont. Formátum: ÉÉÉÉ-HH-NN ÓÓ:PP."
    if not dateTimePattern.match(cleanText):
        raise AppError(errorMessage)
    try:
        return datetime.strptime(cleanText, "%Y-%m-%d %H:%M")
    except ValueError:
        raise AppError(errorMessage) from None


def calculateAge(birthDate, onDate):
    age = onDate.year - birthDate.year
    hadBirthdayThisYear = (onDate.month, onDate.day) >= (birthDate.month, birthDate.day)
    if not hadBirthdayThisYear:
        age -= 1
    return age


def validateBirthDate(text):
    birthDate = parseDate(text)
    today = date.today()
    if birthDate > today:
        raise AppError("A születési dátum nem lehet a jövőben.")
    if calculateAge(birthDate, today) < minimumAge:
        raise AppError("A regisztrációhoz legalább 16 évesnek kell lenned.")
    return birthDate


def validateText(text, fieldName):
    cleanText = text.strip()
    if not 2 <= len(cleanText) <= 150:
        raise AppError(f"A(z) {fieldName} 2–150 karakter hosszú legyen.")
    return cleanText
