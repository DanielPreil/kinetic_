import argparse

from kinetic.appmenu import runApp
from kinetic.console import enableColors
from kinetic.database import defaultDatabasePath, initDatabase


def parseArguments():
    parser = argparse.ArgumentParser(description="KINETIC – sportszakosztály-kezelő")
    parser.add_argument("--reset", action="store_true", help="az adatbázis újralétrehozása friss tesztadatokkal")
    parser.add_argument("--db", default=defaultDatabasePath, help="az adatbázisfájl útvonala")
    return parser.parse_args()


def main():
    arguments = parseArguments()
    enableColors()
    connection = initDatabase(arguments.db, reset=arguments.reset)
    try:
        runApp(connection)
    except (KeyboardInterrupt, EOFError):
        print()
        print("Viszlát!")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
