import getpass

import clubs
import console
import security
import users


def print_trainings(connection, club_id):
    trainings = clubs.list_upcoming_trainings(connection, club_id)
    if len(trainings) == 0:
        print("Nincs közelgő edzés.")
        return
    print(f"{'Időpont':18}{'Helyszín':28}Leírás")
    for start_time, location, description in trainings:
        print(f"{start_time:18}{location:28}{description}")


def print_members(connection, club_id):
    print(f"{'Név':20}{'E-mail':25}Szerepkör")
    for membership_id, name, email, role in clubs.list_members(connection, club_id):
        print(f"{name:20}{email:25}{clubs.role_labels[role]}")


def handle_create_training(connection, club_id, role):
    print_trainings(connection, club_id)
    while True:
        start_time = input("Időpont (ÉÉÉÉ-HH-NN ÓÓ:PP): ").strip()
        error = security.check_future_time(start_time)
        if error == "":
            break
        print(error)
    while True:
        location = input("Helyszín: ").strip()
        error = security.check_text(location)
        if error == "":
            break
        print(error)
    description = input("Leírás (Enter = nincs): ").strip()
    print(clubs.create_training(connection, role, club_id, start_time, location, description))
    print("A közelgő edzések most:")
    print_trainings(connection, club_id)


def handle_invite(connection, club_id, role):
    print(clubs.create_invitation(connection, role, club_id))


def handle_requests(connection, club_id, role):
    requests = clubs.list_pending_requests(connection, club_id)
    if len(requests) == 0:
        print("Nincs függőben lévő kérelem.")
        return
    options = []
    for membership_id, name, email in requests:
        options.append(name + " (" + email + ")")
    choice = console.ask_menu_choice(options)
    if choice == 0:
        return
    membership_id = requests[choice - 1][0]
    print(clubs.accept_request(connection, role, membership_id))
    print("A frissített taglista:")
    print_members(connection, club_id)


def show_club_stats(connection, club_id):
    print(f"{'Szerepkör':12}Létszám")
    for member_role, count in clubs.get_role_stats(connection, club_id):
        print(f"{clubs.role_labels[member_role]:12}{count}")
    total, upcoming = clubs.get_training_stats(connection, club_id)
    print()
    print(f"Edzések összesen: {total}, ebből közelgő: {upcoming}")


def handle_change_role(connection, club_id, role):
    members = clubs.list_members(connection, club_id)
    options = []
    for membership_id, name, email, member_role in members:
        options.append(name + " – " + clubs.role_labels[member_role])
    choice = console.ask_menu_choice(options)
    if choice == 0:
        return
    membership_id = members[choice - 1][0]
    print("Új szerepkör:")
    role_choice = console.ask_menu_choice(["Vezető", "Edző", "Sportoló"])
    if role_choice == 0:
        return
    roles = ["leader", "coach", "member"]
    new_role = roles[role_choice - 1]
    print(clubs.change_role(connection, role, club_id, membership_id, new_role))
    print("A frissített taglista:")
    print_members(connection, club_id)


def run_club_menu(connection, membership_id):
    while True:
        club_id, role, club_name, sport = clubs.get_membership(connection, membership_id)
        console.print_header(f"{club_name} ({sport}) – {clubs.role_labels[role]}")
        options = ["Közelgő edzések"]
        if role in clubs.staff_roles:
            options.append("Tagok listája")
            options.append("Edzés kiírása")
            options.append("Meghívókód generálása")
            options.append("Csatlakozási kérelmek")
            options.append("Szakosztály statisztika")
        if role == "leader":
            options.append("Szerepkör módosítása")
        choice = console.ask_menu_choice(options)
        if choice == 0:
            return
        selected = options[choice - 1]
        if selected == "Közelgő edzések":
            print_trainings(connection, club_id)
        elif selected == "Tagok listája":
            print_members(connection, club_id)
        elif selected == "Edzés kiírása":
            handle_create_training(connection, club_id, role)
        elif selected == "Meghívókód generálása":
            handle_invite(connection, club_id, role)
        elif selected == "Csatlakozási kérelmek":
            handle_requests(connection, club_id, role)
        elif selected == "Szakosztály statisztika":
            show_club_stats(connection, club_id)
        elif selected == "Szerepkör módosítása":
            handle_change_role(connection, club_id, role)


def handle_my_clubs(connection, user_id):
    my_clubs = clubs.list_user_clubs(connection, user_id)
    if len(my_clubs) == 0:
        print("Még nem vagy tagja egy szakosztálynak sem.")
        return
    print(f"   {'Szakosztály':20}{'Sportág':12}{'Szerepköröm':13}{'Státusz':10}Közelgő edzés")
    for i in range(len(my_clubs)):
        membership_id, club_name, sport, role, status, upcoming = my_clubs[i]
        role_label = clubs.role_labels[role]
        status_label = clubs.status_labels[status]
        print(f"{i + 1}) {club_name:20}{sport:12}{role_label:13}{status_label:10}{upcoming}")
    choice = console.ask_number("Szakosztály sorszáma (0 = vissza): ", 0, len(my_clubs))
    if choice == 0:
        return
    membership_id = my_clubs[choice - 1][0]
    status = my_clubs[choice - 1][4]
    if status == "pending":
        print("A csatlakozási kérelmed még elbírálásra vár.")
        return
    run_club_menu(connection, membership_id)


def handle_create_club(connection, user_id):
    while True:
        name = input("Szakosztály neve: ").strip()
        error = security.check_text(name)
        if error == "":
            break
        print(error)
    while True:
        sport = input("Sportág: ").strip()
        error = security.check_text(sport)
        if error == "":
            break
        print(error)
    print(clubs.create_club(connection, user_id, name, sport))


def handle_join_with_code(connection, user_id):
    code = input("Meghívókód: ").strip()
    print(clubs.join_with_code(connection, user_id, code))


def run_main_menu(connection, user_id, user_name):
    options = ["Szakosztályaim", "Új szakosztály létrehozása", "Csatlakozás meghívókóddal"]
    while True:
        console.print_header(f"Főmenü – {user_name}")
        choice = console.ask_menu_choice(options, "Kijelentkezés")
        if choice == 0:
            return
        selected = options[choice - 1]
        if selected == "Szakosztályaim":
            handle_my_clubs(connection, user_id)
        elif selected == "Új szakosztály létrehozása":
            handle_create_club(connection, user_id)
        elif selected == "Csatlakozás meghívókóddal":
            handle_join_with_code(connection, user_id)


def handle_login(connection):
    email = input("E-mail-cím: ").strip()
    password = getpass.getpass("Jelszó: ")
    user = users.login_user(connection, email, password)
    if user is None:
        print("Hibás e-mail-cím vagy jelszó.")
        return
    user_id, user_name = user
    print(f"Üdv, {user_name}!")
    run_main_menu(connection, user_id, user_name)


def handle_registration(connection):
    while True:
        name = input("Név: ").strip()
        error = security.check_text(name)
        if error == "":
            break
        print(error)
    while True:
        email = input("E-mail-cím: ").strip()
        error = security.check_email(email)
        if error == "" and users.is_email_taken(connection, email):
            error = "Ez az e-mail-cím már foglalt."
        if error == "":
            break
        print(error)
    while True:
        password = getpass.getpass("Jelszó: ")
        error = security.check_password(password)
        if error == "":
            break
        print(error)
    while getpass.getpass("Jelszó újra: ") != password:
        print("A két jelszó nem egyezik.")
    while True:
        birth_date = input("Születési dátum (ÉÉÉÉ-HH-NN): ").strip()
        error = security.check_birth_date(birth_date)
        if error == "":
            break
        print(error)
    users.register_user(connection, name, email, password, birth_date)
    print(f"Sikeres regisztráció, {name}! Most már bejelentkezhetsz.")


def run_app(connection):
    options = ["Bejelentkezés", "Regisztráció"]
    while True:
        console.print_header("KINETIC – sportszakosztály-kezelő")
        choice = console.ask_menu_choice(options, "Kilépés")
        if choice == 0:
            print("Viszlát!")
            return
        selected = options[choice - 1]
        if selected == "Bejelentkezés":
            handle_login(connection)
        elif selected == "Regisztráció":
            handle_registration(connection)
