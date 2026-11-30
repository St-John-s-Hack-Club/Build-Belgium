#Code under a source-available license. See more info in LICENSE
#Author: Merlin Van Cranem 
#Contact: vancranemmerlin@gmail.com
#https://github.com/Lenchanteu
#Last modifications: 30/11/2026 by Merlin Van Cranem
import sqlite3


DATABASE = "database/notes.db"


def add_entry(uname, email, subject, message):
    conn = sqlite3.connect(DATABASE)

    try:
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO notes (uname, email, subject, message)
            VALUES (?, ?, ?, ?)
        """, (uname, email, subject, message))

        conn.commit()

    finally:
        conn.close()

def create_table():
    conn = sqlite3.connect(DATABASE)
    try:
        cur = conn.cursor()
        cur.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            uname TEXT NOT NULL,
            email TEXT NOT NULL,
            subject TEXT NOT NULL,
            message TEXT NOT NULL
        );
    """)
        conn.commit()
    finally:
        conn.close()

    
def delete_table():
    con = sqlite3.connect(DATABASE)
    try:
        cur = con.cursor()
        cur.execute("DROP TABLE notes")
        con.commit()   
    finally:
        con.close() 

def dac(): #create and delete table
    delete_table()
    create_table()