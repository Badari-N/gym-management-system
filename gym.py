import mysql.connector as ms
from datetime import datetime
import sys
from config import DB_HOST, DB_USER, DB_PASSWORD, ADMIN_NAME, ADMIN_PHONE, ADMIN_ADDRESS, ADMIN_PASSWORD
try:
    conn = ms.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
    )
    cur = conn.cursor()
except ms.Error as err:
    print(f"Error connecting to MySQL: {err}")
    sys.exit(1)

cur.execute("CREATE DATABASE IF NOT EXISTS gym;")
conn.commit()
cur.execute("USE gym;")

cur.execute("""
CREATE TABLE IF NOT EXISTS user(
    uid INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50),
    account_lvl VARCHAR(2),
    pid INT,
    cost INT,
    phone VARCHAR(10),
    address VARCHAR(200),
    password VARCHAR(25)
);
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS plans(
    pid INT PRIMARY KEY,
    pname VARCHAR(50),
    pduration INT,
    pcost INT NOT NULL
);
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS bill(
    bid INT PRIMARY KEY NOT NULL AUTO_INCREMENT,
    bdate DATE NOT NULL,
    buid INT,
    bname VARCHAR(50),
    bcost INT NOT NULL
);
""")
conn.commit()

cur.execute("SELECT COUNT(*) FROM plans;")
if cur.fetchone()[0] == 0:
    cur.execute("""
    INSERT INTO plans (pid, pname, pduration, pcost) VALUES
        (1, 'day', 1, 200),
        (2, 'week', 7, 500),
        (3, 'month', 30, 1500),
        (4, 'year', 365, 12500)
    ;""")
    conn.commit()

def encrypt(p):
    key = {"0": ")", "1": "!", "2": "@", "3": "#", "4": "$", "5": "%", "6": "^", "7": "&", "8": "*", "9": "("}
    password = ""
    for l in p:
        password += key[l]
    return password

def decrypt(p):
    inv_key = {v: k for k, v in {"0": ")", "1": "!", "2": "@", "3": "#", "4": "$", "5": "%", "6": "^", "7": "&", "8": "*", "9": "("}.items()}
    password = ""
    for l in p:
        password += inv_key[l]
    return password


cur.execute("SELECT COUNT(*) FROM user;")
if cur.fetchone()[0] == 0:
    cur.execute("INSERT INTO user VALUES (1, %s, 'II', 4, 12500, %s, %s, %s);", (ADMIN_NAME, ADMIN_PHONE, ADMIN_ADDRESS, encrypt(ADMIN_PASSWORD)))

    conn.commit()




def new_account():
    name = input("name: ")
    password = input("password [number only]: ")
    print("""
    plans:
        1] day   | 200
        2] week  | 500
        3] month | 1500
        4] year  | 12500
""")
    plan = input("plan [enter number]: ")
    if not plan.isdigit():
        print("Invalid plan input. Please enter a number.")
        return

    cur.execute("SELECT pcost FROM plans WHERE pid = %s", (plan,))
    result = cur.fetchone()
    if result is None:
        print("Invalid plan ID.")
        return
    cost = result[0]
    
    ph = input("phone: ")
    addr = input("address: ")
    
    sql = "INSERT INTO user VALUES(NULL, %s, 'I', %s, %s, %s, %s, %s);"
    values = (name, plan, cost, ph, addr, encrypt(password))
    cur.execute(sql, values)
    conn.commit()
    print("your account has been created.")


def del_account(uid):
    try:
        if input("are you sure? [yes/no]: ").lower() == "yes":
            cur.execute("SELECT account_lvl FROM user WHERE uid = %s;", (uid,))
            if cur.fetchone()[0] == "I":
                cur.execute("DELETE FROM user WHERE uid = %s;", (uid,))
                conn.commit()
            else:
                acc = input("uid of account to be deleted: ")
                cur.execute("DELETE FROM user WHERE uid = %s;", (acc,))
                conn.commit()
            print("the account is now deleted.")
        else:
            return
    except ms.Error as err:
        print(f"Error: {err}")
    except IndexError:
        print("Error: Account not found.")


def change_plan(uid):
    try:
        print("""
    plans:
        1] day   | 200
        2] week  | 500
        3] month | 1500
        4] year  | 12500
""")
        cur.execute("SELECT account_lvl FROM user WHERE uid = %s;", (uid,))
        account_level = cur.fetchone()[0]

        if account_level == "I":
            target_uid = uid
        else:
            target_uid = input("uid of account to be changed: ")
            
        plan_id = input("new plan [enter number]: ")
        if not plan_id.isdigit():
            print("Invalid plan input. Please enter a number.")
            return

        cur.execute("SELECT pcost FROM plans WHERE pid = %s;", (plan_id,))
        new_cost_result = cur.fetchone()
        if new_cost_result is None:
            print("Invalid plan ID.")
            return

        new_cost = new_cost_result[0]
        sql = "UPDATE user SET pid = %s, cost = %s WHERE uid = %s;"
        values = (plan_id, new_cost, target_uid)
        cur.execute(sql, values)
        conn.commit()
        print("the account plan is now updated.")
    except ms.Error as err:
        print(f"Database error: {err}")
    except IndexError:
        print("Error: User not found.")
    except ValueError:
        print("Invalid input. Please enter a number.")


def bill(uid):
    if input("are you sure [yes/no]: ").lower() == "yes":
        cur.execute("SELECT * FROM user WHERE uid = %s;", (uid,))
        user_rec = cur.fetchone()
        
        if not user_rec:
            print("Error: User record not found.")
            return

        print(f"""
    bill preview:   [ bill ID | date | user ID | username | amount ]
                    [ bid | {datetime.date(datetime.now())} | {user_rec[0]} | {user_rec[1]} | {user_rec[4]} ]
""")

        if input("proceed? [yes/no]: ").lower() == "yes":
            sql = "INSERT INTO bill (bdate, buid, bname, bcost) VALUES (%s, %s, %s, %s);"
            values = (datetime.date(datetime.now()), user_rec[0], user_rec[1], user_rec[4])
            cur.execute(sql, values)
            conn.commit()
            print("you have been billed successfully.")
        else:
            return
    else:
        return


def display_all(uid):
    inp = input("""
    tables:
        1] user
        2] plans
        3] bill
""")
    dct = {
        "1": "user",
        "2": "plans",
        "3": "bill"
    }
    table_name = dct.get(inp)
    if not table_name:
        print("Invalid table selection.")
        return
        
    cur.execute(f"SELECT * FROM {table_name};")
    for rec in cur.fetchall():
        print(rec)


def god_mode(uid):
    cur.execute("SELECT account_lvl FROM user WHERE uid = %s;", (uid,))
    account_level = cur.fetchone()
    if not account_level or account_level[0] == "I":
        print("Access denied. This is an admin-only function.")
        return
    else:
        try:
            command = input("enter mysql update command:\n")
            if not command.strip().upper().startswith("UPDATE"):
                print("Only UPDATE commands are allowed for safety.")
                return
            cur.execute(command)
            conn.commit()
            print("data updated.")
        except ms.Error as err:
            print(f"Error executing command: {err}")
        except Exception as e:
            print(f"An unexpected error occurred: {e}")


def log_in(uid):
    cur.execute("SELECT name, account_lvl FROM user WHERE uid = %s;", (uid,))
    result = cur.fetchone()
    
    if not result:
        print("Error: User not found after login. This should not happen.")
        return

    name, account_level = result

    print(f"Welcome back {name}")

    if account_level == "I":
        while True:
            b = input("""
|-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X|
|                        MENU                                   |
|                                                               |
|    1] see your gym information                                |
|                                                               |
|    2] change plan                                             |
|                                                               |
|    3] print bill                                              |
|                                                               |
|    4] logout                                                  |
|                                                               |
|    5] delete account                                          |
|-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X|
""")
            if b == "1":
                 cur.execute("SELECT * FROM user WHERE uid = %s;", (uid,))
                 user_info = cur.fetchone()
                 if user_info:
                    print("--- Your Account Information ---")
                    print(f"UID: {user_info[0]}")
                    print(f"Name: {user_info[1]}")
                    print(f"Account Level: {user_info[2]}")
                    print(f"Plan ID: {user_info[3]}")
                    print(f"Cost: {user_info[4]}")
                    print(f"Phone: {user_info[5]}")
                    print(f"Address: {user_info[6]}")
                 else:
                    print("Could not retrieve user information.")
            elif b == "2":
                change_plan(uid)
            elif b == "3":
                bill(uid)
            elif b == "4":
                print("Logging out...")
                return
            elif b == "5":
                del_account(uid)
                return
            else:
                print("invalid input")
    else:
        while True:
            b = input("""
|-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X|
|                        MENU                                   |
|                                                               |
|    1] see your gym information                                |
|                                                               |
|    2] change your plan                                        |
|                                                               |
|    3] print bill                                              |
|                                                               |
|    4] see all gym members's information                       |
|                                                               |
|    5] update any record                                       |
|                                                               |
|    6] delete any record                                       |
|                                                               |
|    7] logout                                                  |
|-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X|
""")
            if b == "1":
                cur.execute("SELECT * FROM user WHERE uid = %s;", (uid,))
                print(cur.fetchone())
            elif b == "2":
                change_plan(uid)
            elif b == "3":
                bill(uid)
            elif b == "4":
                display_all(uid)
            elif b == "5":
                god_mode(uid)
            elif b == "6":
                del_account(uid)
            elif b == "7":
                print("Logging out...")
                return
            else:
                print("invalid input")


def main():
    while True:
        inp = input("""
    MENU:
        1] log in
        2] new account
        3] exit
""")
        if inp == "1":
            username = input("username: ")
            password = input("password: ")
            cur.execute("SELECT uid FROM user WHERE name = %s AND password = %s;", (username, encrypt(password)))
            rec = cur.fetchone()
            if rec is None:
                print("incorrect details.")
            else:
                log_in(rec[0])
        elif inp == "2":
            new_account()
        elif inp == "3":
            print("thank you")
            break
        else:
            print("invalid input")


if __name__ == "__main__":
    try:
        main()
    finally:
        if 'cur' in locals() and cur:
            cur.close()
        if 'conn' in locals() and conn:
            conn.close()
