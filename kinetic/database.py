import sqlite3
from pathlib import Path

from kinetic.seed import seedDatabase

projectRoot = Path(__file__).resolve().parent.parent
defaultDatabasePath = projectRoot / "data" / "kinetic.db"
schemaPath = projectRoot / "sql" / "schema.sql"


def openConnection(databasePath):
    Path(databasePath).parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(databasePath)
    connection.row_factory = sqlite3.Row
    # SQLite-ban a külső kulcs ellenőrzése alapból ki van kapcsolva, kapcsolatonként be kell kapcsolni.
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def createTables(connection):
    schemaScript = schemaPath.read_text(encoding="utf-8")
    connection.executescript(schemaScript)
    connection.execute("PRAGMA foreign_keys = ON")


def tablesExist(connection):
    query = """
        SELECT COUNT(*) FROM sqlite_master
        WHERE type = 'table' AND name = ?
    """
    tableCount = connection.execute(query, ("users",)).fetchone()[0]
    return tableCount > 0


def initDatabase(databasePath, reset=False):
    databaseFile = Path(databasePath)
    if reset and databaseFile.exists():
        databaseFile.unlink()
    connection = openConnection(databasePath)
    if not tablesExist(connection):
        createTables(connection)
        seedDatabase(connection)
    return connection
