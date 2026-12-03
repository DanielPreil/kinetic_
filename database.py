import datetime
import os
import sqlite3

import security

project_folder = os.path.dirname(os.path.abspath(__file__))
database_path = os.path.join(project_folder, "kinetic.db")
schema_path = os.path.join(project_folder, "sql", "schema.sql")

seed_users = [
    ("Kovács Péter", "peter@kinetic.hu", "1985-04-12"),
    ("Nagy Anna", "anna@kinetic.hu", "1992-09-03"),
    ("Szabó Bence", "bence@kinetic.hu", "2004-06-21"),
    ("Tóth Eszter", "eszter@kinetic.hu", "2006-02-14"),
    ("Varga Máté", "mate@kinetic.hu", "2005-11-30"),
    ("Horváth Lili", "lili@kinetic.hu", "2007-08-08"),
    ("Kiss Dóra", "dora@kinetic.hu", "2003-03-17"),
    ("Molnár Gergő", "gergo@kinetic.hu", "2001-12-05"),
]
seed_clubs = [
    ("Győri Atlétika", "atlétika", 1),
    ("Rába Úszó SE", "úszás", 2),
]
seed_memberships = [
    (1, 1, "leader", "active"),
    (2, 1, "coach", "active"),
    (3, 1, "member", "active"),
    (4, 1, "member", "active"),
    (5, 1, "member", "active"),
    (6, 1, "member", "active"),
    (7, 1, "member", "pending"),
    (2, 2, "leader", "active"),
    (1, 2, "coach", "active"),
    (3, 2, "member", "active"),
]


def open_database():
    database_file_existed = os.path.exists(database_path)
    connection = sqlite3.connect(database_path)
    connection.execute("PRAGMA foreign_keys = ON")
    if not database_file_existed:
        create_tables(connection)
        insert_test_data(connection)
    return connection


def create_tables(connection):
    schema_file = open(schema_path, encoding="utf-8")
    schema_sql = schema_file.read()
    schema_file.close()
    connection.executescript(schema_sql)


def date_from_today(days):
    return str(datetime.date.today() + datetime.timedelta(days))


def insert_test_data(connection):
    invitations = [
        (1, "KINETIC7", date_from_today(7) + " 23:59"),
        (1, "REGI2025", date_from_today(-1) + " 23:59"),
    ]
    trainings = [
        (1, date_from_today(-7) + " 18:00", "Olimpiai Sportpark, Győr", "Állóképességi edzés"),
        (1, date_from_today(-2) + " 18:00", "Olimpiai Sportpark, Győr", "Technikai edzés"),
        (1, date_from_today(0) + " 17:00", "Olimpiai Sportpark, Győr", "Gyorsasági edzés"),
        (1, date_from_today(2) + " 18:00", "ETO Park, Győr", "Házi verseny"),
        (1, date_from_today(5) + " 17:30", "Olimpiai Sportpark, Győr", "30 m sprint felmérés"),
        (2, date_from_today(1) + " 07:00", "Aqua Sportközpont, Győr", "Reggeli úszóedzés"),
    ]
    password_hash = security.hash_password("Kinetic123")
    for name, email, birth_date in seed_users:
        query = "INSERT INTO users (name, email, password_hash, birth_date) VALUES (?, ?, ?, ?)"
        connection.execute(query, (name, email, password_hash, birth_date))
    for name, sport, created_by in seed_clubs:
        query = "INSERT INTO clubs (name, sport, created_by) VALUES (?, ?, ?)"
        connection.execute(query, (name, sport, created_by))
    for user_id, club_id, role, status in seed_memberships:
        query = "INSERT INTO memberships (user_id, club_id, role, status) VALUES (?, ?, ?, ?)"
        connection.execute(query, (user_id, club_id, role, status))
    for club_id, code, expires_at in invitations:
        query = "INSERT INTO invitations (club_id, code, expires_at) VALUES (?, ?, ?)"
        connection.execute(query, (club_id, code, expires_at))
    for club_id, start_time, location, description in trainings:
        query = "INSERT INTO trainings (club_id, start_time, location, description) VALUES (?, ?, ?, ?)"
        connection.execute(query, (club_id, start_time, location, description))
    connection.commit()
