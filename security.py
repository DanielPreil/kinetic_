import datetime
import hashlib
import random


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def generate_invite_code():
    characters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    code = ""
    for i in range(8):
        code = code + random.choice(characters)
    return code


def check_text(text):
    if len(text) < 2 or len(text) > 100:
        return "2–100 karakter hosszú legyen."
    return ""


def check_email(email):
    if "@" not in email or "." not in email or " " in email:
        return "Érvénytelen e-mail-cím."
    return ""


def check_password(password):
    has_digit = False
    for character in password:
        if character in "0123456789":
            has_digit = True
    if len(password) < 8 or not has_digit:
        return "A jelszó legalább 8 karakter legyen, és legyen benne számjegy."
    return ""


def check_birth_date(text):
    if len(text) != 10:
        return "Érvénytelen dátum. Formátum: ÉÉÉÉ-HH-NN."
    try:
        birth_date = datetime.date.fromisoformat(text)
    except ValueError:
        return "Érvénytelen dátum. Formátum: ÉÉÉÉ-HH-NN."
    days = (datetime.date.today() - birth_date).days
    if days < 16 * 365:
        return "A regisztrációhoz legalább 16 évesnek kell lenned."
    return ""


def check_future_time(text):
    if len(text) != 16 or text[10] != " ":
        return "Érvénytelen időpont. Formátum: ÉÉÉÉ-HH-NN ÓÓ:PP."
    try:
        start_time = datetime.datetime.fromisoformat(text)
    except ValueError:
        return "Érvénytelen időpont. Formátum: ÉÉÉÉ-HH-NN ÓÓ:PP."
    if start_time <= datetime.datetime.now():
        return "Az időpont a jövőben legyen."
    return ""
