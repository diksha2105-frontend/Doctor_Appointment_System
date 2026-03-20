import mysql.connector

def get_connection():
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="diksha@123456789",
        database="doctor_appointment_db",
        port=3307
    )
    return conn