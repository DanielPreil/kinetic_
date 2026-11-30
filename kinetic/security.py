import hashlib
import hmac
import secrets

hashIterations = 200_000
inviteAlphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
inviteCodeLength = 8


def hashPassword(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, hashIterations)
    return f"{hashIterations}${salt.hex()}${digest.hex()}"


def verifyPassword(password, storedHash):
    try:
        iterations, saltHex, expectedDigestHex = storedHash.split("$")
        salt = bytes.fromhex(saltHex)
        iterationCount = int(iterations)
    except ValueError:
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterationCount)
    return hmac.compare_digest(digest.hex(), expectedDigestHex)


def generateInviteCode():
    characters = []
    for _ in range(inviteCodeLength):
        characters.append(secrets.choice(inviteAlphabet))
    return "".join(characters)
