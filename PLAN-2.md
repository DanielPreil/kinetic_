# KINETIC – Végrehajtási terv AI agent számára

> **Agentnek:** Olvasd végig az egészet, mielőtt bármit létrehozol. Utána a 8. fejezet fázisai szerint haladj, és minden fázis végén futtasd le az ellenőrzést.
>
> - Ahol a terv pontos nevet, SQL-t, feliratot vagy adatot ad meg, azt **szó szerint** használd.
> - Ahol mozgásteret hagy, a legegyszerűbb, legolvashatóbb megoldást válaszd.
> - A **2. fejezet kódstílus-szabályai minden sorra kötelezők.**
> - Git, tesztmappa, prezentáció és extra dokumentáció **nem kell**.

---

## 0. A projekt

**Kinetic**: konzolos, menüs Python alkalmazás sportszakosztályok működtetéséhez, SQLite adatbázissal. Egyetemi Adatbázisok tárgy csoportos projektje. Csapat: Szántó Áron (ZJTEE6), Preil Dániel (EKWA84).

A szakosztályvezető létrehozza a szakosztályát, és meghívókóddal vesz fel tagokat. Az edző edzéseket ír ki és jelenlétet vezet. A rendszer figyeli a sportolók sportorvosi engedélyének lejáratát. Egy felhasználó több szakosztályban is lehet, és a szerepköre szakosztályonként eltérhet.

**Szint:** az órai telefonkönyv és Jukebox példák stílusa, kicsit rendezettebben. A kötelező jó gyakorlatok az órai anyagból:
- paraméteres SQL (`?`) mindenhol;
- megszorítások a sémában;
- hash-elt jelszó;
- szerepkör szerinti menü;
- egy-két statisztikai lekérdezés (COUNT, SUM, GROUP BY, LEFT JOIN).

**Keretek:**
- Python 3.10+, **csak standard könyvtár**.
- Fusson Windows, macOS és Linux alatt is (útvonalak `pathlib`-bal).
- Az adatbázis egyetlen fájl: `data/kinetic.db`.
- Indítás: `python main.py`. Friss tesztadatokkal: `python main.py --reset`.
- A felület szövegei magyarul, ékezetekkel. Az azonosítók angolul.

---

## 1. Mappastruktúra (pontosan ez)

```
kinetic-projekt/
├── main.py
├── README.md
├── sql/
│   └── schema.sql
├── data/
│   └── kinetic.db          (generált, a végén benne marad)
└── kinetic/
    ├── __init__.py         (üres)
    ├── database.py         kapcsolat, séma létrehozása, inicializálás
    ├── seed.py             tesztadatok
    ├── security.py         jelszó-hash, meghívókód
    ├── validation.py       AppError + bemenet-ellenőrzés
    ├── models.py           domain osztályok, magyar címkék, jogosultságok
    ├── users.py            regisztráció, belépés, figyelmeztetések
    ├── clubs.py            szakosztály, tagok, szerepkörök
    ├── invitations.py      meghívókód, csatlakozás, kérelmek elbírálása
    ├── trainings.py        edzések
    ├── attendance.py       jelenléti ív, statisztika
    ├── medical.py          sportorvosi lista és lejárat
    ├── console.py          kiíró/bekérő segédfüggvények
    ├── appmenu.py          nyitó- és főmenü
    └── clubmenu.py         egy szakosztály menüje
```

---

## 2. Kódstílus-szabályok (kötelező)

1. **Elnevezés: camelCase mindenhol.** Ez vonatkozik a változókra, függvényekre, paraméterekre, a modul szintű „konstansokra” és a dataclass-mezőkre is. **Tilos a CSUPA_NAGYBETŰS név.** Az osztálynevek PascalCase-ek (`Membership`). A fájlnevek kisbetűsek. Az SQL-ben a tábla- és oszlopnevek maradnak a séma szerinti snake_case-ben, mert az az adatbázis világa.
   - jó: `medicalWarningDays = 30`, `membershipId`, `def listUpcomingTrainings(...)`
   - rossz: `MEDICAL_WARNING_DAYS`, `m`, `mid`, `d`, `def list_tr(...)`
2. **Beszédes nevek.** Egybetűs vagy rövidített név csak ott lehet, ahol egyértelmű (pl. `index` sem kell, ha `enumerate` helyett jobb név adható). A függvénynév igével kezdődik, és megmondja, mit csinál: `createClub`, `countActiveLeaders`, `printAttendanceSheet`.
3. **Behúzás: 4 szóköz**, tabulátor sehol.
4. **Egy függvény = egy feladat.** Ha egy függvény „és”-sel írható le, bontsd szét. Irányérték: legfeljebb kb. 25 sor.
5. **Lapos szerkezet.** Legfeljebb **2 szint** egymásba ágyazás (for-ban if: oké; for-ban for-ban if: nem). Ennek eszközei: korai `return` / `raise` (guard clause), és a belső ciklus kiemelése külön függvénybe.
6. **Nincs „okos” egysoros megoldás.** Nincs egymásba ágyazott list comprehension, nincs láncolt feltételes kifejezés (`a if x else b if y else c`), és nincs hosszú, többszörösen láncolt hívás. A comprehension csak akkor megengedett, ha egyszerű és rövid (`[row["name"] for row in rows]`). Minden mást írj ki rendes ciklusként vagy köztes, beszédes nevű változóval.
7. **Kommentek csak ott, ahol tényleg kell.** Ilyen például az, hogy miért kell a `PRAGMA foreign_keys = ON`. Nincs docstring minden függvényre, és nincs „ez egy ciklus” típusú komment.
8. **SQL csak `?` paraméterrel.** Soha nem f-stringgel, `%`-kal, `+`-szal vagy `.format()`-tal. Az SQL szöveget a függvényen belül egy `query` (vagy beszédesebb nevű) változóba tedd, többsoros `"""` stringként.
9. Minden író művelet (INSERT/UPDATE/DELETE) `with connection:` blokkban fut, ez commitol.
10. A felhasználónak szóló hibák `AppError(„magyar üzenet”)` formában dobódnak. A menü elkapja, és kiírja. Más kivételt a menü nem nyel el.

---

## 3. Adatbázis séma – `sql/schema.sql` (szó szerint)

SQLite-on lefuttatva és ellenőrizve: a duplikált e-mail, a nem létező dátum, az ismeretlen szerepkör, a nem létező külső kulcs és a dupla tagság mind hibát dob, a tagság törlése kaszkádolva viszi a jelenléti sorait.

```sql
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
```

**Formátumok:**
- Dátum: `YYYY-MM-DD`.
- Időpont: `YYYY-MM-DD HH:MM:SS` (helyi idő).
- A felhasználó az időpontot `YYYY-MM-DD HH:MM` alakban adja meg.

**Eltérések az eredetileg beadott diagramtól** (a README-ben röviden indokolni kell):
- A `BLOB` típusok `TEXT` típusúak lettek, CHECK-kel.
- `password` → `password_hash`.
- `clubs.leader_id` → `created_by`, mert a vezető a `memberships.role` mezőből derül ki, és így nincs redundancia.

---

## 4. Szerepkörök és jogosultságok

**Címkék** (a `models.py`-ban):
- `roleLabels = {"leader": "Vezető", "coach": "Edző", "member": "Sportoló"}`
- `statusLabels = {"pending": "Függőben", "active": "Aktív", "rejected": "Elutasítva"}`
- `trainingTypeLabels = {"training": "Edzés", "match": "Mérkőzés", "assessment": "Felmérés", "other": "Egyéb"}`

**Jogosultságok** (`models.py`):
```python
memberPermissions = {"viewTrainings", "viewOwnStats", "viewOwnMedical"}
coachPermissions = memberPermissions | {
    "viewMembers", "manageTrainings", "takeAttendance", "viewClubStats",
    "manageMedical", "createInvite", "reviewRequests",
}
leaderPermissions = coachPermissions | {"changeRoles"}
rolePermissions = {
    "member": memberPermissions,
    "coach": coachPermissions,
    "leader": leaderPermissions,
}

def hasPermission(membership, permission): ...      # csak aktív tagságra lehet True
def requirePermission(membership, permission): ...  # ha nincs jog: AppError("Ehhez a művelethez nincs jogosultságod.")
```
Minden író függvény a `clubs` / `invitations` / `trainings` / `attendance` / `medical` modulban az első sorában `requirePermission(...)`-t hív. A menü pedig csak az engedélyezett pontokat mutatja.

---

## 5. Modulok

### 5.1 `database.py`
- `projectRoot = Path(__file__).resolve().parent.parent`
- `defaultDatabasePath = projectRoot / "data" / "kinetic.db"`
- `schemaPath = projectRoot / "sql" / "schema.sql"`
- `openConnection(databasePath)`: létrehozza a `data` mappát, ha kell. Beállítja: `connection.row_factory = sqlite3.Row` és `PRAGMA foreign_keys = ON`. (Ide kell komment: SQLite-ban a külső kulcs ellenőrzése alapból ki van kapcsolva.)
- `createTables(connection)`: `executescript` a `schema.sql`-ből (UTF-8), utána újra `PRAGMA foreign_keys = ON`.
- `tablesExist(connection) -> bool`: `sqlite_master`-ben van-e `users` tábla (paraméteresen).
- `initDatabase(databasePath, reset=False)`: ha `reset` és a fájl létezik, törli. Kapcsolatot nyit. Ha nincsenek táblák: `createTables` + `seedDatabase`. Visszaadja a kapcsolatot.

### 5.2 `security.py`
```python
import hashlib
import hmac
import secrets

hashIterations = 200_000
inviteAlphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
inviteCodeLength = 8


def hashPassword(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, hashIterations)
    return f"{hashIterations}${salt.hex()}${digest.hex()}"


def verifyPassword(password, storedHash):
    iterations, saltHex, expectedDigestHex = storedHash.split("$")
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(saltHex), int(iterations))
    return hmac.compare_digest(digest.hex(), expectedDigestHex)


def generateInviteCode():
    characters = []
    for _ in range(inviteCodeLength):
        characters.append(secrets.choice(inviteAlphabet))
    return "".join(characters)
```

### 5.3 `validation.py`
`class AppError(Exception)`, és ezek a függvények (hibánál mind `AppError`-t dob):

| Függvény | Szabály | Üzenet |
|---|---|---|
| `validateName(name)` | `strip()`, 2–100 karakter | „A név 2–100 karakter hosszú legyen.” |
| `validateEmail(email)` | `strip().lower()`, regex `^[^@\s]+@[^@\s]+\.[^@\s]+$` | „Érvénytelen e-mail-cím.” |
| `validatePassword(password)` | legalább 8 karakter, van benne betű és számjegy | „A jelszó legalább 8 karakter legyen, és tartalmazzon betűt és számot is.” |
| `parseDate(text)` | `YYYY-MM-DD` → `date` | „Érvénytelen dátum. Formátum: ÉÉÉÉ-HH-NN.” |
| `parseDateTime(text)` | `YYYY-MM-DD HH:MM` → `datetime` | „Érvénytelen időpont. Formátum: ÉÉÉÉ-HH-NN ÓÓ:PP.” |
| `calculateAge(birthDate, onDate)` | életkor években | – |
| `validateBirthDate(text)` | `parseDate`, nem jövőbeli, legalább 16 éves | „A születési dátum nem lehet a jövőben.” / „A regisztrációhoz legalább 16 évesnek kell lenned.” |
| `validateText(text, fieldName)` | `strip()`, 2–150 karakter | „A(z) {fieldName} 2–150 karakter hosszú legyen.” |

### 5.4 `models.py`
A címkék és jogosultságok (4. fejezet), plus négy dataclass. Mindegyiknek van egy `fromRow(row)` classmethodja, amely **explicit** módon képezi le a snake_case oszlopokat camelCase mezőkre:
- `User`: `id, name, email, birthDate`
- `Club`: `id, name, sport, createdBy`
- `Membership`: `id, userId, clubId, role, status, medicalExpiry`, plus `roleLabel` és `isActive` property
- `Training`: `id, clubId, startTime, location, type, description`, plus `typeLabel` property és `displayTime` property (az első 16 karakter)

Példa:
```python
@dataclass
class Membership:
    id: int
    userId: int
    clubId: int
    role: str
    status: str
    medicalExpiry: str | None

    @classmethod
    def fromRow(cls, row):
        return cls(
            id=row["id"],
            userId=row["user_id"],
            clubId=row["club_id"],
            role=row["role"],
            status=row["status"],
            medicalExpiry=row["medical_expiry"],
        )
```

### 5.5 `users.py`
- `registerUser(connection, name, email, password, passwordAgain, birthDateText) -> User`: validálás sorban. Ha a két jelszó eltér: „A két jelszó nem egyezik.” Foglalt e-mail (`sqlite3.IntegrityError`) esetén: „Ez az e-mail-cím már foglalt.”
- `loginUser(connection, email, password) -> User | None`: `SELECT id, name, email, birth_date, password_hash FROM users WHERE email = ?`, majd `verifyPassword`. Bármilyen hibánál `None`.
- `getMedicalWarnings(connection, userId) -> list[Row]`: a 30 napon belül lejáró vagy már lejárt engedélyek:
  ```sql
  SELECT clubs.name AS club_name, memberships.medical_expiry,
         CAST(julianday(memberships.medical_expiry) - julianday(?) AS INTEGER) AS days_left
  FROM memberships
  JOIN clubs ON clubs.id = memberships.club_id
  WHERE memberships.user_id = ? AND memberships.status = 'active'
    AND memberships.medical_expiry IS NOT NULL
    AND julianday(memberships.medical_expiry) - julianday(?) <= ?
  ORDER BY days_left
  ```
  A paraméterek: `(today, userId, today, medicalWarningDays)`, ahol `today = date.today().isoformat()`.

### 5.6 `clubs.py`
- `createClub(connection, user, name, sport) -> Club`. Egy `with connection:` blokkban: a club INSERT, majd a membership INSERT (`leader`, `active`). Ha már van ilyen név és sportág: „Ilyen nevű és sportágú szakosztály már létezik.”
- `listUserClubs(connection, userId) -> list[Row]`:
  ```sql
  SELECT memberships.id AS membership_id, clubs.name AS club_name, clubs.sport,
         memberships.role, memberships.status
  FROM memberships
  JOIN clubs ON clubs.id = memberships.club_id
  WHERE memberships.user_id = ? AND memberships.status IN ('active', 'pending')
  ORDER BY clubs.name
  ```
- `getMembership(connection, membershipId) -> Membership | None`
- `getClub(connection, clubId) -> Club`
- `findClubMember(connection, clubId, membershipId) -> Membership`: ha nem létezik vagy más klubé, akkor `AppError("Nincs ilyen tag ebben a szakosztályban.")`.
- `listMembers(connection, membership) -> list[Row]` (`viewMembers`):
  ```sql
  SELECT memberships.id AS membership_id, users.name, users.email, memberships.role
  FROM memberships
  JOIN users ON users.id = memberships.user_id
  WHERE memberships.club_id = ? AND memberships.status = 'active'
  ORDER BY CASE memberships.role WHEN 'leader' THEN 0 WHEN 'coach' THEN 1 ELSE 2 END, users.name
  ```
- `countActiveLeaders(connection, clubId) -> int`
- `changeRole(connection, membership, targetMembershipId, newRole)` (`changeRoles`). Ha a cél jelenleg vezető, az új szerep nem vezető, és ő az egyetlen aktív vezető: „A szakosztálynak legalább egy vezetője kell legyen.”

### 5.7 `invitations.py`
- `inviteDefaultValidDays = 7`
- `createInvitation(connection, membership, validDays) -> tuple[str, str]` (`createInvite`). `validDays` 1–30 lehet. A lejárat: `(ma + validDays) 23:59:59`. Kódütközés esetén új kódot generál (legfeljebb 5 próbálkozás). Visszaad: `(code, expiresAt)`.
- `joinWithCode(connection, user, code) -> str` (a klub nevét adja vissza). Sorrendben:
  1. `code.strip().upper()`;
  2. nincs ilyen kód → „Érvénytelen meghívókód.”;
  3. lejárt → „Ez a meghívókód lejárt.”;
  4. ha már van tagsága: aktív → „Már tagja vagy ennek a szakosztálynak.”; függőben → „Már van függőben lévő kérelmed ebbe a szakosztályba.”; elutasított → visszaállítja `pending`-re;
  5. különben INSERT (`member`, `pending`).

  A lépéseket kis segédfüggvényekre kell bontani: `findInvitation`, `ensureNotExpired`, `existingMembership`, …
- `listPendingRequests(connection, membership) -> list[Row]` (`reviewRequests`)
- `reviewRequest(connection, membership, targetMembershipId, accept: bool)` (`reviewRequests`): a cél `pending` legyen ugyanabban a klubban. Elfogadáskor `active`, elutasításkor `rejected` lesz.

### 5.8 `trainings.py`
- `createTraining(connection, membership, startText, location, trainingType, description)` (`manageTrainings`). Az időpont `parseDateTime`, és **jövőbeli** kell legyen („Az edzés időpontja a jövőben legyen.”). A helyszín `validateText`. Az üres leírás `None`.
- `listUpcomingTrainings(connection, membership) -> list[Training]` (`viewTrainings`): `start_time >= most`, időrendben, legfeljebb 10.
- `listRecentTrainings(connection, membership) -> list[Training]` (`takeAttendance`): `ORDER BY start_time DESC LIMIT 15`.
- `findClubTraining(connection, clubId, trainingId) -> Training`: ha nincs, vagy más klubé: „Nincs ilyen edzés.”
- `deleteTraining(connection, membership, trainingId)` (`manageTrainings`)

### 5.9 `attendance.py`
- `getAttendanceSheet(connection, membership, trainingId) -> list[Row]` (`takeAttendance`):
  ```sql
  SELECT memberships.id AS membership_id, users.name,
         COALESCE(attendance.is_present, 0) AS is_present,
         attendance.id IS NOT NULL AS is_recorded
  FROM memberships
  JOIN users ON users.id = memberships.user_id
  LEFT JOIN attendance
         ON attendance.membership_id = memberships.id AND attendance.training_id = ?
  WHERE memberships.club_id = ? AND memberships.status = 'active' AND memberships.role = 'member'
  ORDER BY users.name
  ```
- `setPresence(connection, membership, trainingId, targetMembershipId, isPresent)` (`takeAttendance`):
  ```sql
  INSERT INTO attendance (training_id, membership_id, is_present) VALUES (?, ?, ?)
  ON CONFLICT (training_id, membership_id) DO UPDATE SET is_present = excluded.is_present
  ```
- `markUnrecordedAbsent(connection, membership, trainingId) -> int`: a nem rögzítetteket 0-val menti, és visszaadja a darabszámot.
- `getClubAttendanceStats(connection, membership) -> list[Row]` (`viewClubStats`):
  ```sql
  SELECT users.name,
         COUNT(attendance.id) AS recorded_count,
         COALESCE(SUM(attendance.is_present), 0) AS present_count,
         ROUND(100.0 * SUM(attendance.is_present) / COUNT(attendance.id), 1) AS present_percent
  FROM memberships
  JOIN users ON users.id = memberships.user_id
  LEFT JOIN attendance ON attendance.membership_id = memberships.id
  WHERE memberships.club_id = ? AND memberships.status = 'active' AND memberships.role = 'member'
  GROUP BY memberships.id, users.name
  ORDER BY present_percent DESC, users.name
  ```
- `getOwnAttendanceSummary(connection, membership) -> tuple[int, int]` (`viewOwnStats`): `(recordedCount, presentCount)`.

### 5.10 `medical.py`
- `medicalWarningDays = 30`, `medicalCriticalDays = 14`
- `classifyDaysLeft(daysLeft) -> tuple[str, str]`: `(color, label)`. Egyszerű if-láncként, korai return-ökkel:
  - `None` → `("gray", "nincs megadva")`
  - `< 0` → `("red", "LEJÁRT ({-daysLeft} napja)")`
  - `<= 14` → `("red", "{daysLeft} nap van hátra")`
  - `<= 30` → `("yellow", …)`
  - különben `("green", …)`
- `listClubMedical(connection, membership) -> list[Row]` (`manageMedical`):
  ```sql
  SELECT memberships.id AS membership_id, users.name, memberships.medical_expiry,
         CAST(julianday(memberships.medical_expiry) - julianday(?) AS INTEGER) AS days_left
  FROM memberships
  JOIN users ON users.id = memberships.user_id
  WHERE memberships.club_id = ? AND memberships.status = 'active' AND memberships.role = 'member'
  ORDER BY memberships.medical_expiry IS NULL, days_left, users.name
  ```
- `setMedicalExpiry(connection, membership, targetMembershipId, dateText)` (`manageMedical`): az üres szöveg NULL-t jelent. A cél aktív sportoló ugyanabban a klubban.
- `getOwnMedicalStatus(membership) -> tuple[str, str]` (`viewOwnMedical`): a `classifyDaysLeft` eredménye a saját dátumra.

### 5.11 `console.py`
- `enableColors()`: Windows-on `os.system("")`.
- `colorText(text, color)`: ANSI-kódokkal; a `color` értéke `red`, `yellow`, `green`, `gray` vagy `cyan` lehet.
- `printHeader(title)`: üres sor, majd `=== title ===` cyan színnel.
- `printSuccess(message)`, `printError(message)`, `printWarning(message)`: zöld, piros, sárga.
- `printTable(headers, rows, rowColors=None)`: az oszlopszélességet a leghosszabb cella adja; balra igazít, a fejléc alá `-` vonalat húz. Előbb padol, aztán színez. Üres listánál: „(nincs megjeleníthető adat)”.
- `askText(prompt, allowEmpty=False) -> str`
- `askPassword(prompt) -> str`: `getpass.getpass`
- `askNumber(prompt, minimum, maximum) -> int`: ismétel, amíg érvényes számot nem kap.
- `askMenuChoice(options) -> int`: kiírja `1) …`, …, `0) Vissza`, majd az `askNumber`-rel kéri be a választást.
- `chooseFromList(items, describeItem) -> item | None`: számozott lista, a 0 jelentése vissza.
- `askYesNo(prompt) -> bool`: a válasz `i` / `n`.
- `waitForEnter()`

### 5.12 `appmenu.py`
`runApp(connection)`: a nyitóképernyő ciklusa.

```
=== KINETIC – sportszakosztály-kezelő ===
1) Bejelentkezés
2) Regisztráció
0) Kilépés
```

**Bejelentkezés** (e-mail + jelszó):
- hibánál: „Hibás e-mail-cím vagy jelszó.”;
- sikernél: „Üdv, {név}!”, majd a sportorvosi figyelmeztetések, például: „Győri Atlétika: a sportorvosi engedélyed 5 nap múlva lejár.” vagy „… LEJÁRT 3 napja.”;
- utána a főmenü.

**Regisztráció:** név, e-mail, jelszó, jelszó újra, születési dátum.

**Főmenü:**
```
=== Főmenü – {név} ===
1) Szakosztályaim
2) Új szakosztály létrehozása
3) Csatlakozás meghívókóddal
0) Kijelentkezés
```
- **Szakosztályaim:** táblázat (Szakosztály, Sportág, Szerepköröm, Státusz). Választás után, ha aktív: `runClubMenu`. Ha függőben: „A csatlakozási kérelmed még elbírálásra vár.”
- **Új szakosztály:** „Létrejött: {név}. Te vagy a szakosztály vezetője.”
- **Csatlakozás:** „Csatlakozási kérelem elküldve: {klub}. A vezető vagy az edző hagyja jóvá.”

Minden menüpont-kezelő külön függvény (pl. `handleLogin`, `handleRegistration`, `handleCreateClub`, `handleJoinWithCode`). Ezek `try / except AppError` szerkezetben futnak, `printError`-ral.

### 5.13 `clubmenu.py`
`runClubMenu(connection, user, membership)`. Fejléc: `=== {klub} ({sportág}) – {szerepkör} ===`. A menüpontok listája `(felirat, jogosultság, kezelőfüggvény)` hármasokból áll. Csak azok jelennek meg, amelyekre `hasPermission` igaz, folytonos számozással:

| Felirat | Jogosultság |
|---|---|
| Közelgő edzések | viewTrainings |
| Saját jelenléti statisztikám | viewOwnStats |
| Saját sportorvosi státuszom | viewOwnMedical |
| Tagok listája | viewMembers |
| Edzés kiírása | manageTrainings |
| Edzés törlése | manageTrainings |
| Jelenléti ív | takeAttendance |
| Jelenléti statisztika | viewClubStats |
| Sportorvosi lista és lejárat rögzítése | manageMedical |
| Meghívókód generálása | createInvite |
| Csatlakozási kérelmek | reviewRequests |
| Szerepkör módosítása | changeRoles |
| 0) Vissza | – |

**A bemutatóhoz kötelező „előtte → beavatkozás → utána” viselkedés:**

1. **Jelenléti ív:**
   - Edzés választása a legutóbbiak közül.
   - Kiíródik az ív (Név, Jelenlét):
     - `[x] jelen` zölden;
     - `[ ] hiányzik` pirosan;
     - `[ ] nincs rögzítve` szürkén.
   - Prompt: „Sorszámok a jelenlét átváltásához (pl. 1,3), 0 = kész: ”. A megadott sorok állapota átvált, és **az ív újra kiíródik**.
   - A `0`-nál, ha van nem rögzített sor: „A nem rögzítetteket hiányzóként mentsem? (i/n)”.
   - A végén: „Jelen: X / Y fő”.
   - Bontás: `printAttendanceSheet`, `parseRowNumbers`, `togglePresences`, `handleAttendance`.
2. **Sportorvosi lista és lejárat rögzítése:**
   - Kiíródik a színkódolt lista (Név, Lejárat, Állapot). Alá jelmagyarázat: „piros: lejárt / 14 napon belül, sárga: 30 napon belül, zöld: rendben”.
   - Kérdés: „Módosítod valakinek a lejáratát? (i/n)”. Igen esetén tag választása, új dátum (az üres a törlést jelenti), mentés, majd **a lista újra kiíródik**.
3. **Csatlakozási kérelmek:** a függő kérelmek listájából választás → „1) Elfogad 2) Elutasít” → utána a **frissített taglista** kiíródik.
4. **Szerepkör módosítása:** taglista → tag választása → új szerep → **frissített taglista**.
5. **Edzés kiírása / törlése:** előtte és utána is kiíródik a közelgő edzések listája.
6. **Jelenléti statisztika:** Név, Rögzített, Jelen, Arány (%). Ha nincs adat, az arány helyén „–” áll.
7. **Meghívókód generálása:** érvényesség napokban (Enter = 7). A kiírás: „Meghívókód: KX7Q2M9P (érvényes: 2026-12-08 23:59-ig)”.

### 5.14 `main.py`
- `argparse` két opcióval: `--reset` (friss tesztadatok) és `--db` (adatbázis útvonal, alapértelmezés: `defaultDatabasePath`).
- Indításkor: `enableColors()`, `initDatabase(...)`, `runApp(connection)`.
- `KeyboardInterrupt` / `EOFError` esetén: „Viszlát!”.
- A végén mindig `connection.close()`.
- `if __name__ == "__main__": main()`

---

## 6. Tesztadatok – `seed.py`

`seedDatabase(connection)`. Egyetlen `with connection:` blokkban fut, kis függvényekre bontva: `insertUsers`, `insertClubs`, `insertMemberships`, `insertInvitations`, `insertTrainings`, `insertAttendance`. **A dátumok a mai naphoz képest relatívak**, két segédfüggvénnyel:
- `dateFromToday(dayOffset)` → `"YYYY-MM-DD"`
- `timeFromToday(dayOffset, clockTime)` → `"YYYY-MM-DD HH:MM:00"`

A beszúrási sorrend a táblázatok sorrendje, így az ID-k kiszámíthatók. **Minden jelszó: `Kinetic123`**.

**users:**

| id | name | email | birth_date |
|---|---|---|---|
| 1 | Kovács Péter | peter@kinetic.hu | 1985-04-12 |
| 2 | Nagy Anna | anna@kinetic.hu | 1992-09-03 |
| 3 | Szabó Bence | bence@kinetic.hu | 2004-06-21 |
| 4 | Tóth Eszter | eszter@kinetic.hu | 2006-02-14 |
| 5 | Varga Máté | mate@kinetic.hu | 2005-11-30 |
| 6 | Horváth Lili | lili@kinetic.hu | 2007-08-08 |
| 7 | Kiss Dóra | dora@kinetic.hu | 2003-03-17 |
| 8 | Molnár Gergő | gergo@kinetic.hu | 2001-12-05 |

**clubs:**

| id | name | sport | created_by |
|---|---|---|---|
| 1 | Győri Atlétika | atlétika | 1 |
| 2 | Rába Úszó SE | úszás | 2 |

**memberships:**

| id | user | club | role | status | medical_expiry |
|---|---|---|---|---|---|
| 1 | Péter | 1 | leader | active | NULL |
| 2 | Anna | 1 | coach | active | NULL |
| 3 | Bence | 1 | member | active | ma + 120 |
| 4 | Eszter | 1 | member | active | ma + 20 |
| 5 | Máté | 1 | member | active | ma + 5 |
| 6 | Lili | 1 | member | active | ma − 3 |
| 7 | Dóra | 1 | member | pending | NULL |
| 8 | Anna | 2 | leader | active | NULL |
| 9 | Péter | 2 | coach | active | NULL |
| 10 | Bence | 2 | member | active | ma + 60 |

**invitations:**
- club 1, `KINETIC7`, lejárat ma + 7, 23:59:59
- club 1, `REGI2025`, lejárat ma − 1, 23:59:59 (ez már lejárt)

**trainings:**

| id | club | start_time | location | type | description |
|---|---|---|---|---|---|
| 1 | 1 | ma − 7, 18:00 | Olimpiai Sportpark, Győr | training | Állóképességi edzés |
| 2 | 1 | ma − 2, 18:00 | Olimpiai Sportpark, Győr | training | Technikai edzés |
| 3 | 1 | ma, 17:00 | Olimpiai Sportpark, Győr | training | Gyorsasági edzés |
| 4 | 1 | ma + 2, 18:00 | ETO Park, Győr | match | Házi verseny |
| 5 | 1 | ma + 5, 17:30 | Olimpiai Sportpark, Győr | assessment | 30 m sprint felmérés |
| 6 | 2 | ma + 1, 07:00 | Aqua Sportközpont, Győr | training | Reggeli úszóedzés |

**attendance** (`training_id`, `membership_id`, `is_present`):
- (1, 3, 1), (1, 4, 1), (1, 5, 0), (1, 6, 1)
- (2, 3, 1), (2, 4, 0), (2, 5, 1), (2, 6, 0)

A 3-as (mai) edzéshez szándékosan nincs sor: ez a jelenléti demó kiinduló állapota.

**Elvárt darabszámok:** users 8, clubs 2, memberships 10, invitations 2, trainings 6, attendance 8.

---

## 7. README.md (magyarul, rövid)

1. Cím, egy bekezdés leírás, csapat (nevek + Neptun-kódok).
2. Futtatás: `python main.py`, illetve a bemutató előtt `python main.py --reset`. Követelmény: Python 3.10+, külső csomag nem kell.
3. Tesztfelhasználók táblázata: e-mail, jelszó `Kinetic123`, szerepkör klubonként. A legfontosabbak: Péter az 1-es klub vezetője, Anna az 1-es klub edzője, Gergő még semmilyen klubnak nem tagja.
4. Szerepkörök és funkciók: a 4. fejezet táblázata, magyar feliratokkal.
5. Adatbázis: a 6 tábla egy-egy mondatban, plusz a 3. fejezet végén felsorolt eltérések.
6. Bemutató forgatókönyv: a 9. fejezet három demója.
7. Biztonság, 3 pontban: paraméteres lekérdezés (SQL injection ellen), PBKDF2 jelszó-hash, szerepkör szerinti jogosultság.

---

## 8. Végrehajtási fázisok

| Fázis | Teendő | Ellenőrzés |
|---|---|---|
| 1 | Mappák, `schema.sql`, `database.py`, `security.py`, `seed.py` | `python -c "from kinetic.database import initDatabase; c = initDatabase(':memory:'); print([c.execute('SELECT COUNT(*) FROM ' + t).fetchone()[0] for t in ('users','clubs','memberships','invitations','trainings','attendance')])"` → `[8, 2, 10, 2, 6, 8]` |
| 2 | `validation.py`, `models.py` | pl. `parseDate("2000-02-30")` → AppError |
| 3 | `users.py`, `clubs.py`, `invitations.py`, `trainings.py`, `attendance.py`, `medical.py` | minden modul importálható; ideiglenes szkripttel (nem kerül a projektbe) lefuttatni a 9. fejezet logikáját a függvényhívások szintjén |
| 4 | `console.py`, `appmenu.py`, `clubmenu.py`, `main.py` | `python main.py --help`; `python main.py --reset` elindul, és `0`-val kilép |
| 5 | `README.md` | – |
| 6 | Kézi végigjátszás: mind a 3 demó (9. fejezet) | minden „utána” állapot a leírt |
| 7 | Végső ellenőrzés, majd `python main.py --reset` és azonnali kilépés, hogy a `data/kinetic.db` friss legyen; `__pycache__` mappák törlése | lent |

**Végső ellenőrzés:**
- [ ] Nincs CSUPA_NAGYBETŰS azonosító: `grep -rnE "^\s*[A-Z][A-Z0-9_]+\s*=" kinetic/ main.py` üres.
- [ ] Nincs snake_case Python-függvény: `grep -rnE "def [a-z]+_[a-z_]+\(" kinetic/ main.py` üres.
- [ ] Nincs tabulátor: `grep -rnP "\t" kinetic/ main.py` üres.
- [ ] Nincs formázott SQL: `grep -rnE "execute\(\s*f[\"']|\.format\(" kinetic/` üres. Egyetlen kivétel az 1. fázis ellenőrző parancsa, de az nincs a projektben.
- [ ] Sehol nincs 2 szintnél mélyebb egymásba ágyazás. A kód átnézésekor ellenőrizd szemmel.
- [ ] `data/kinetic.db` létezik, friss seed-del.

---

## 9. Bemutató forgatókönyvek

Előtte: `python main.py --reset`.

**Demó 1 – Jelenléti ív** (`anna@kinetic.hu`, Győri Atlétika, Edző)
1. Jelenléti statisztika → ELŐTTE: Bence 100%, Eszter, Máté és Lili 50%.
2. Jelenléti ív → a mai „Gyorsasági edzés” → mind a 4 sportoló „nincs rögzítve”.
3. Beírás: `2,4` (Bence, Máté) → az ív újra kiíródik. `0` → hiányzóként mentés: `i`.
4. Jelenléti statisztika → UTÁNA: Bence 100%, Máté 66.7%, Eszter és Lili 33.3%.

**Demó 2 – Csatlakozás meghívókóddal**
1. `gergo@kinetic.hu` → Szakosztályaim: üres.
2. Csatlakozás: `REGI2025` → „Ez a meghívókód lejárt.” Ezután `KINETIC7` → kérelem elküldve. Szakosztályaim: Győri Atlétika, „Függőben”.
3. `peter@kinetic.hu` → Győri Atlétika → Csatlakozási kérelmek → Molnár Gergő → Elfogad → a frissített taglistában Gergő Sportolóként szerepel.

**Demó 3 – Sportorvosi lista** (`anna@kinetic.hu`)
1. ELŐTTE: Lili LEJÁRT (piros), Máté piros, Eszter sárga, Bence zöld.
2. Horváth Lili lejáratának módosítása egy évvel későbbre → UTÁNA: Lili zöld, a lista végén.
3. Bónusz: belépés `mate@kinetic.hu`-val → figyelmeztetés: 5 nap múlva lejár.
4. Bónusz: belépés `' OR '1'='1` e-maillel és jelszóval → „Hibás e-mail-cím vagy jelszó.” (SQL injection ellen védett.)

---

## 10. Amit NEM kell csinálni
- Git, tesztmappa, naplózás, külön dokumentációs fájlok, prezentáció.
- Grafikus felület, ORM, külső csomag.
- Edzés szerkesztése, tag eltávolítása, profil szerkesztése, push értesítés, kiskorúak kezelése, QR-kód. Ezek a prezentáció „Mi van még hátra” diájára kerülnek, nem a kódba.
