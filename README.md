# Kinetic – sportszakosztály-kezelő

A Kinetic konzolos, menüs Python alkalmazás sportszakosztályok működtetéséhez, SQLite adatbázissal. A szakosztályvezető létrehozza a szakosztályát, és meghívókóddal vesz fel tagokat. Az edző edzéseket ír ki és jelenlétet vezet. A rendszer figyeli a sportolók sportorvosi engedélyének lejáratát. Egy felhasználó több szakosztályban is lehet, és a szerepköre szakosztályonként eltérhet. Az alkalmazás az Adatbázisok tárgy csoportos projektjeként készült.

**Csapat:** Szántó Áron (ZJTEE6), Preil Dániel (EKWA84)

## Futtatás

```
python main.py
```

A bemutató előtt friss tesztadatokkal:

```
python main.py --reset
```

Követelmény: Python 3.10 vagy újabb. Külső csomag nem kell, csak a standard könyvtárat használjuk. Az adatbázis egyetlen fájl: `data/kinetic.db`. Más fájl a `--db <útvonal>` kapcsolóval adható meg.

## Tesztfelhasználók

Minden jelszó: `Kinetic123`

| Név | E-mail | Győri Atlétika | Rába Úszó SE |
|---|---|---|---|
| Kovács Péter | peter@kinetic.hu | Vezető | Edző |
| Nagy Anna | anna@kinetic.hu | Edző | Vezető |
| Szabó Bence | bence@kinetic.hu | Sportoló | Sportoló |
| Tóth Eszter | eszter@kinetic.hu | Sportoló | – |
| Varga Máté | mate@kinetic.hu | Sportoló | – |
| Horváth Lili | lili@kinetic.hu | Sportoló | – |
| Kiss Dóra | dora@kinetic.hu | Sportoló (függőben) | – |
| Molnár Gergő | gergo@kinetic.hu | – | – |

A legfontosabbak: Péter a Győri Atlétika vezetője, Anna a Győri Atlétika edzője, Gergő pedig még egyetlen szakosztálynak sem tagja.

Érvényes meghívókód: `KINETIC7` (Győri Atlétika, 7 napig érvényes). Lejárt meghívókód: `REGI2025`.

## Szerepkörök és funkciók

A jogosultság mindig egy adott szakosztálybeli, aktív tagsághoz tartozik. A menü csak az engedélyezett pontokat mutatja, és minden író művelet a végrehajtás előtt is ellenőrzi a jogosultságot.

| Menüpont | Sportoló | Edző | Vezető |
|---|:---:|:---:|:---:|
| Közelgő edzések | ✓ | ✓ | ✓ |
| Saját jelenléti statisztikám | ✓ | ✓ | ✓ |
| Saját sportorvosi státuszom | ✓ | ✓ | ✓ |
| Tagok listája | | ✓ | ✓ |
| Edzés kiírása | | ✓ | ✓ |
| Edzés törlése | | ✓ | ✓ |
| Jelenléti ív | | ✓ | ✓ |
| Jelenléti statisztika | | ✓ | ✓ |
| Sportorvosi lista és lejárat rögzítése | | ✓ | ✓ |
| Meghívókód generálása | | ✓ | ✓ |
| Csatlakozási kérelmek | | ✓ | ✓ |
| Szerepkör módosítása | | | ✓ |

## Adatbázis

A séma a `sql/schema.sql` fájlban van. Hat táblából áll:

- **users**: a regisztrált felhasználók (név, egyedi e-mail-cím, jelszó-hash, születési dátum).
- **clubs**: a szakosztályok (név, sportág, létrehozó). A név és a sportág párosa egyedi.
- **memberships**: a felhasználó és a szakosztály kapcsolata, a szerepkörrel, a státusszal (függőben, aktív, elutasítva) és a sportorvosi engedély lejáratával.
- **invitations**: a szakosztályok meghívókódjai, lejárati időponttal.
- **trainings**: a kiírt edzések, mérkőzések és felmérések (időpont, helyszín, típus, leírás).
- **attendance**: a jelenléti ív sorai: melyik tag melyik edzésen volt jelen, illetve hiányzott.

Az adatok helyességét megszorítások védik: `NOT NULL`, `UNIQUE`, `CHECK` (szerepkör, státusz, dátumformátum) és külső kulcsok `ON DELETE CASCADE`-del.

**Eltérések az eredetileg beadott diagramtól:**

- A `BLOB` típusú mezők `TEXT` típusúak lettek, és `CHECK` megszorítás ellenőrzi a formátumukat. A dátumokat így olvasható, rendezhető `ÉÉÉÉ-HH-NN` szövegként tároljuk.
- A `password` mező neve `password_hash` lett, mert a jelszót soha nem tároljuk nyíltan, csak a hash-ét.
- A `clubs.leader_id` helyett `created_by` szerepel. A vezető(ke)t a `memberships.role` mező adja meg, így ugyanaz az adat nincs két helyen tárolva (nincs redundancia), és egy szakosztálynak több vezetője is lehet.

## Bemutató forgatókönyv

Előtte: `python main.py --reset`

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

## Biztonság

1. **Paraméteres lekérdezések:** minden SQL utasítás `?` helyőrzővel kapja meg az értékeket, a felhasználói bemenet soha nem kerül bele az SQL szövegébe. Ez véd az SQL injection ellen.
2. **PBKDF2 jelszó-hash:** a jelszavakat véletlen sóval, 200 000 iterációs PBKDF2-HMAC-SHA256 algoritmussal hash-eljük. Az ellenőrzés időzítéses támadás ellen védett összehasonlítással (`hmac.compare_digest`) történik.
3. **Szerepkör szerinti jogosultság:** a menü csak az adott szerepkörben engedélyezett pontokat mutatja, és minden író művelet a végrehajtás előtt külön is ellenőrzi a jogosultságot (`requirePermission`). Így egy sportoló akkor sem tud például edzést kiírni, ha a menün kívülről próbálkozik.
