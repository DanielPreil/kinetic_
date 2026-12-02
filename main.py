import database
import menu

connection = database.open_database()
menu.run_app(connection)
connection.close()
