import os

import database

if os.path.exists(database.database_path):
    os.remove(database.database_path)
    print("Az adatbázis törölve. A következő indításkor friss tesztadatokkal jön létre.")
else:
    print("Az adatbázis még nem létezik, nincs mit törölni.")
