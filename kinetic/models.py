# A "str | None" típusjelölés így Python 3.9 alatt is működik (nem értékelődik ki futáskor).
from __future__ import annotations

from dataclasses import dataclass

from kinetic.validation import AppError

roleLabels = {"leader": "Vezető", "coach": "Edző", "member": "Sportoló"}
statusLabels = {"pending": "Függőben", "active": "Aktív", "rejected": "Elutasítva"}
trainingTypeLabels = {"training": "Edzés", "match": "Mérkőzés", "assessment": "Felmérés", "other": "Egyéb"}

memberPermissions = {"viewTrainings", "viewOwnStats", "viewOwnMedical"}
coachPermissions = memberPermissions | {
    "viewMembers", "manageTrainings", "takeAttendance", "viewClubStats",
    "manageMedical", "createInvite", "reviewRequests",
}
leaderPermissions = coachPermissions | {"changeRoles"}
rolePermissions = {
    "member": memberPermissions,
    "coach": coachPermissions,
    "leader": leaderPermissions,
}


@dataclass
class User:
    id: int
    name: str
    email: str
    birthDate: str

    @classmethod
    def fromRow(cls, row):
        return cls(
            id=row["id"],
            name=row["name"],
            email=row["email"],
            birthDate=row["birth_date"],
        )


@dataclass
class Club:
    id: int
    name: str
    sport: str
    createdBy: int

    @classmethod
    def fromRow(cls, row):
        return cls(
            id=row["id"],
            name=row["name"],
            sport=row["sport"],
            createdBy=row["created_by"],
        )


@dataclass
class Membership:
    id: int
    userId: int
    clubId: int
    role: str
    status: str
    medicalExpiry: str | None

    @classmethod
    def fromRow(cls, row):
        return cls(
            id=row["id"],
            userId=row["user_id"],
            clubId=row["club_id"],
            role=row["role"],
            status=row["status"],
            medicalExpiry=row["medical_expiry"],
        )

    @property
    def roleLabel(self):
        return roleLabels[self.role]

    @property
    def isActive(self):
        return self.status == "active"


@dataclass
class Training:
    id: int
    clubId: int
    startTime: str
    location: str
    type: str
    description: str | None

    @classmethod
    def fromRow(cls, row):
        return cls(
            id=row["id"],
            clubId=row["club_id"],
            startTime=row["start_time"],
            location=row["location"],
            type=row["type"],
            description=row["description"],
        )

    @property
    def typeLabel(self):
        return trainingTypeLabels[self.type]

    @property
    def displayTime(self):
        return self.startTime[:16]


def hasPermission(membership, permission):
    if membership is None or not membership.isActive:
        return False
    allowedPermissions = rolePermissions.get(membership.role, set())
    return permission in allowedPermissions


def requirePermission(membership, permission):
    if not hasPermission(membership, permission):
        raise AppError("Ehhez a művelethez nincs jogosultságod.")
