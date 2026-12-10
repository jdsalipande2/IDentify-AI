from app.database import initialize_database, get_connection

initialize_database()

connection = get_connection()

try:
    cursor = connection.execute("PRAGMA table_info(id_records)")

    print("ID Records Table Structure:\n")

    for column in cursor.fetchall():
        print(f"{column['name']} - {column['type']}")

finally:
    connection.close()