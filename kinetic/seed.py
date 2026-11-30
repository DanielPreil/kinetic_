from datetime import date, timedelta

from kinetic.security import hashPassword

seedPassword = "Kinetic123"


def dateFromToday(dayOffset):
    targetDate = date.today() + timedelta(days=dayOffset)
    return targetDate.isoformat()


def timeFromToday(dayOffset, clockTime):
    return f"{dateFromToday(dayOffset)} {clockTime}:00"


def insertUsers(connection):
    users = [
        ("Kovács Péter", "peter@kinetic.hu", "1985-04-12"),
        ("Nagy Anna", "anna@kinetic.hu", "1992-09-03"),
        ("Szabó Bence", "bence@kinetic.hu", "2004-06-21"),
        ("Tóth Eszter", "eszter@kinetic.hu", "2006-02-14"),
        ("Varga Máté", "mate@kinetic.hu", "2005-11-30"),
        ("Horváth Lili", "lili@kinetic.hu", "2007-08-08"),
        ("Kiss Dóra", "dora@kinetic.hu", "2003-03-17"),
        ("Molnár Gergő", "gergo@kinetic.hu", "2001-12-05"),
    ]
    query = """
        INSERT INTO users (name, email, password_hash, birth_date)
        VALUES (?, ?, ?, ?)
    """
    for name, email, birthDate in users:
        connection.execute(query, (name, email, hashPassword(seedPassword), birthDate))


def insertClubs(connection):
    clubs = [
        ("Győri Atlétika", "atlétika", 1),
        ("Rába Úszó SE", "úszás", 2),
    ]
    query = """
        INSERT INTO clubs (name, sport, created_by)
        VALUES (?, ?, ?)
    """
    connection.executemany(query, clubs)


def insertMemberships(connection):
    memberships = [
        (1, 1, "leader", "active", None),
        (2, 1, "coach", "active", None),
        (3, 1, "member", "active", dateFromToday(120)),
        (4, 1, "member", "active", dateFromToday(20)),
        (5, 1, "member", "active", dateFromToday(5)),
        (6, 1, "member", "active", dateFromToday(-3)),
        (7, 1, "member", "pending", None),
        (2, 2, "leader", "active", None),
        (1, 2, "coach", "active", None),
        (3, 2, "member", "active", dateFromToday(60)),
    ]
    query = """
        INSERT INTO memberships (user_id, club_id, role, status, medical_expiry)
        VALUES (?, ?, ?, ?, ?)
    """
    connection.executemany(query, memberships)


def insertInvitations(connection):
    invitations = [
        (1, "KINETIC7", dateFromToday(7) + " 23:59:59"),
        (1, "REGI2025", dateFromToday(-1) + " 23:59:59"),
    ]
    query = """
        INSERT INTO invitations (club_id, code, expires_at)
        VALUES (?, ?, ?)
    """
    connection.executemany(query, invitations)


def insertTrainings(connection):
    trainings = [
        (1, timeFromToday(-7, "18:00"), "Olimpiai Sportpark, Győr", "training", "Állóképességi edzés"),
        (1, timeFromToday(-2, "18:00"), "Olimpiai Sportpark, Győr", "training", "Technikai edzés"),
        (1, timeFromToday(0, "17:00"), "Olimpiai Sportpark, Győr", "training", "Gyorsasági edzés"),
        (1, timeFromToday(2, "18:00"), "ETO Park, Győr", "match", "Házi verseny"),
        (1, timeFromToday(5, "17:30"), "Olimpiai Sportpark, Győr", "assessment", "30 m sprint felmérés"),
        (2, timeFromToday(1, "07:00"), "Aqua Sportközpont, Győr", "training", "Reggeli úszóedzés"),
    ]
    query = """
        INSERT INTO trainings (club_id, start_time, location, type, description)
        VALUES (?, ?, ?, ?, ?)
    """
    connection.executemany(query, trainings)


def insertAttendance(connection):
    attendanceRows = [
        (1, 3, 1), (1, 4, 1), (1, 5, 0), (1, 6, 1),
        (2, 3, 1), (2, 4, 0), (2, 5, 1), (2, 6, 0),
    ]
    query = """
        INSERT INTO attendance (training_id, membership_id, is_present)
        VALUES (?, ?, ?)
    """
    connection.executemany(query, attendanceRows)


def seedDatabase(connection):
    with connection:
        insertUsers(connection)
        insertClubs(connection)
        insertMemberships(connection)
        insertInvitations(connection)
        insertTrainings(connection)
        insertAttendance(connection)
