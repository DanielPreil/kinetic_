import database
import menu

connection = database.init_database()
menu.run_app(connection)
connection.close()
