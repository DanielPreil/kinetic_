import security


def is_email_taken(connection, email):
    query = "SELECT COUNT(*) FROM users WHERE email = ?"
    count = connection.execute(query, (email,)).fetchone()[0]
    return count > 0


def register_user(connection, name, email, password, birth_date):
    query = "INSERT INTO users (name, email, password_hash, birth_date) VALUES (?, ?, ?, ?)"
    connection.execute(query, (name, email, security.hash_password(password), birth_date))
    connection.commit()


def login_user(connection, email, password):
    query = "SELECT id, name FROM users WHERE email = ? AND password_hash = ?"
    return connection.execute(query, (email, security.hash_password(password))).fetchone()
