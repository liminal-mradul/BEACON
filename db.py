import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'MAC-1313',
    'database': 'beacon'
}

def get_connection():
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        if connection.is_connected():
            return connection
    except Error as e:
        print(f"Error while connecting to MySQL: {e}")
        return None

def execute_query(query, params=None, fetch=False):
    connection = get_connection()
    if connection is None:
        return None
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(query, params or ())
        if fetch:
            result = cursor.fetchall()
            connection.commit()
            return result
        connection.commit()
        return cursor.lastrowid
    except Error as e:
        print(f"Error executing query: {e}")
        connection.rollback()
        return None
    finally:
        cursor.close()
        connection.close()