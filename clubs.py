import datetime

import security

role_labels = {"leader": "Vezető", "coach": "Edző", "member": "Sportoló"}
status_labels = {"pending": "Függőben", "active": "Aktív"}
staff_roles = ["coach", "leader"]
no_permission = "Ehhez a művelethez nincs jogosultságod."


def now_text():
    return str(datetime.datetime.now())[:16]


def get_membership(connection, membership_id):
    query = """
        SELECT memberships.club_id, memberships.role, clubs.name, clubs.sport
        FROM memberships
        JOIN clubs ON clubs.id = memberships.club_id
        WHERE memberships.id = ?
    """
    return connection.execute(query, (membership_id,)).fetchone()


def create_club(connection, user_id, name, sport):
    find_query = "SELECT COUNT(*) FROM clubs WHERE name = ? AND sport = ?"
    count = connection.execute(find_query, (name, sport)).fetchone()[0]
    if count > 0:
        return "Ilyen nevű és sportágú szakosztály már létezik."
    club_query = "INSERT INTO clubs (name, sport, created_by) VALUES (?, ?, ?)"
    connection.execute(club_query, (name, sport, user_id))
    id_query = "SELECT id FROM clubs WHERE name = ? AND sport = ?"
    club_id = connection.execute(id_query, (name, sport)).fetchone()[0]
    membership_query = "INSERT INTO memberships (user_id, club_id, role, status) VALUES (?, ?, 'leader', 'active')"
    connection.execute(membership_query, (user_id, club_id))
    connection.commit()
    return f"Létrejött: {name}. Te vagy a szakosztály vezetője."


def list_user_clubs(connection, user_id):
    query = """
        SELECT memberships.id, clubs.name, clubs.sport, memberships.role, memberships.status,
               COUNT(trainings.id)
        FROM memberships
        JOIN clubs ON clubs.id = memberships.club_id
        LEFT JOIN trainings ON trainings.club_id = clubs.id AND trainings.start_time >= ?
        WHERE memberships.user_id = ?
        GROUP BY memberships.id
        ORDER BY clubs.name
    """
    return connection.execute(query, (now_text(), user_id)).fetchall()


def list_members(connection, club_id):
    query = """
        SELECT memberships.id, users.name, users.email, memberships.role
        FROM memberships
        JOIN users ON users.id = memberships.user_id
        WHERE memberships.club_id = ? AND memberships.status = 'active'
        ORDER BY CASE memberships.role WHEN 'leader' THEN 0 WHEN 'coach' THEN 1 ELSE 2 END, users.name
    """
    return connection.execute(query, (club_id,)).fetchall()


def change_role(connection, role, club_id, target_membership_id, new_role):
    if role != "leader":
        return no_permission
    role_query = "SELECT role FROM memberships WHERE id = ?"
    target_role = connection.execute(role_query, (target_membership_id,)).fetchone()[0]
    leader_query = "SELECT COUNT(*) FROM memberships WHERE club_id = ? AND role = 'leader' AND status = 'active'"
    leader_count = connection.execute(leader_query, (club_id,)).fetchone()[0]
    if target_role == "leader" and new_role != "leader" and leader_count == 1:
        return "A szakosztálynak legalább egy vezetője kell legyen."
    update_query = "UPDATE memberships SET role = ? WHERE id = ?"
    connection.execute(update_query, (new_role, target_membership_id))
    connection.commit()
    return "A szerepkör módosítva."


def create_invitation(connection, role, club_id):
    if role not in staff_roles:
        return no_permission
    code = security.generate_invite_code()
    expires_at = str(datetime.date.today() + datetime.timedelta(7)) + " 23:59"
    query = "INSERT INTO invitations (club_id, code, expires_at) VALUES (?, ?, ?)"
    connection.execute(query, (club_id, code, expires_at))
    connection.commit()
    return f"Meghívókód: {code} (érvényes: {expires_at}-ig)"


def join_with_code(connection, user_id, code):
    invitation_query = """
        SELECT invitations.club_id, invitations.expires_at, clubs.name
        FROM invitations
        JOIN clubs ON clubs.id = invitations.club_id
        WHERE invitations.code = ?
    """
    invitation = connection.execute(invitation_query, (code.upper(),)).fetchone()
    if invitation is None:
        return "Érvénytelen meghívókód."
    club_id, expires_at, club_name = invitation
    if expires_at < now_text():
        return "Ez a meghívókód lejárt."
    status_query = "SELECT status FROM memberships WHERE user_id = ? AND club_id = ?"
    existing = connection.execute(status_query, (user_id, club_id)).fetchone()
    if existing is not None:
        if existing[0] == "active":
            return "Már tagja vagy ennek a szakosztálynak."
        return "Már van függőben lévő kérelmed ebbe a szakosztályba."
    insert_query = "INSERT INTO memberships (user_id, club_id, role, status) VALUES (?, ?, 'member', 'pending')"
    connection.execute(insert_query, (user_id, club_id))
    connection.commit()
    return f"Csatlakozási kérelem elküldve: {club_name}. A vezető vagy az edző hagyja jóvá."


def list_pending_requests(connection, club_id):
    query = """
        SELECT memberships.id, users.name, users.email
        FROM memberships
        JOIN users ON users.id = memberships.user_id
        WHERE memberships.club_id = ? AND memberships.status = 'pending'
        ORDER BY users.name
    """
    return connection.execute(query, (club_id,)).fetchall()


def accept_request(connection, role, target_membership_id):
    if role not in staff_roles:
        return no_permission
    query = "UPDATE memberships SET status = 'active' WHERE id = ?"
    connection.execute(query, (target_membership_id,))
    connection.commit()
    return "A kérelem elfogadva."


def list_upcoming_trainings(connection, club_id):
    query = """
        SELECT start_time, location, description
        FROM trainings
        WHERE club_id = ? AND start_time >= ?
        ORDER BY start_time
        LIMIT 10
    """
    return connection.execute(query, (club_id, now_text())).fetchall()


def create_training(connection, role, club_id, start_time, location, description):
    if role not in staff_roles:
        return no_permission
    query = "INSERT INTO trainings (club_id, start_time, location, description) VALUES (?, ?, ?, ?)"
    connection.execute(query, (club_id, start_time, location, description))
    connection.commit()
    return "Az edzés kiírva."


def get_role_stats(connection, club_id):
    query = """
        SELECT role, COUNT(*)
        FROM memberships
        WHERE club_id = ? AND status = 'active'
        GROUP BY role
        ORDER BY CASE role WHEN 'leader' THEN 0 WHEN 'coach' THEN 1 ELSE 2 END
    """
    return connection.execute(query, (club_id,)).fetchall()


def get_training_stats(connection, club_id):
    total_query = "SELECT COUNT(*) FROM trainings WHERE club_id = ?"
    upcoming_query = "SELECT COUNT(*) FROM trainings WHERE club_id = ? AND start_time >= ?"
    total = connection.execute(total_query, (club_id,)).fetchone()[0]
    upcoming = connection.execute(upcoming_query, (club_id, now_text())).fetchone()[0]
    return total, upcoming
