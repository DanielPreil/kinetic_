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
    iterations, saltHex, expectedDigestHex = storedHash.split("$")
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(saltHex), int(iterations))
    return hmac.compare_digest(digest.hex(), expectedDigestHex)


def generateInviteCode():
    characters = []
    for _ in range(inviteCodeLength):
        characters.append(secrets.choice(inviteAlphabet))
    return "".join(characters)
