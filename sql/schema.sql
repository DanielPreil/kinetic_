PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS attendance;
DROP TABLE IF EXISTS trainings;
DROP TABLE IF EXISTS invitations;
DROP TABLE IF EXISTS memberships;
DROP TABLE IF EXISTS clubs;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    birth_date    TEXT NOT NULL CHECK (date(birth_date) = birth_date)
);

CREATE TABLE clubs (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT    NOT NULL,
    sport      TEXT    NOT NULL,
    created_by INTEGER NOT NULL REFERENCES users(id),
    UNIQUE (name, sport)
);

CREATE TABLE memberships (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    club_id        INTEGER NOT NULL REFERENCES clubs(id) ON DELETE CASCADE,
    role           TEXT    NOT NULL DEFAULT 'member'
                           CHECK (role IN ('leader', 'coach', 'member')),
    status         TEXT    NOT NULL DEFAULT 'pending'
                           CHECK (status IN ('pending', 'active', 'rejected')),
    medical_expiry TEXT    CHECK (medical_expiry IS NULL OR date(medical_expiry) = medical_expiry),
    UNIQUE (user_id, club_id)
);

CREATE TABLE invitations (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    club_id    INTEGER NOT NULL REFERENCES clubs(id) ON DELETE CASCADE,
    code       TEXT    NOT NULL UNIQUE,
    expires_at TEXT    NOT NULL
);

CREATE TABLE trainings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    club_id     INTEGER NOT NULL REFERENCES clubs(id) ON DELETE CASCADE,
    start_time  TEXT    NOT NULL,
    location    TEXT    NOT NULL,
    type        TEXT    NOT NULL DEFAULT 'training'
                        CHECK (type IN ('training', 'match', 'assessment', 'other')),
    description TEXT
);

CREATE TABLE attendance (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    training_id   INTEGER NOT NULL REFERENCES trainings(id) ON DELETE CASCADE,
    membership_id INTEGER NOT NULL REFERENCES memberships(id) ON DELETE CASCADE,
    is_present    INTEGER NOT NULL DEFAULT 0 CHECK (is_present IN (0, 1)),
    UNIQUE (training_id, membership_id)
);
