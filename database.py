import sys, sqlite3, time


def dict_factory(cursor, row):
    columns = [col[0] for col in cursor.description]
    return {key: value for key, value in zip(columns, row)}


class AlseyDatabase:
    def __init__(self):
        self.conn = sqlite3.connect("data/alsey.data.db")
        self.conn.row_factory = dict_factory
        with open("schema.sql", "r") as schema:
            self.conn.executescript(schema.read())
    
    def insert_message(self, msg_data:tuple):
        cur = self.conn.cursor()
        cur.execute("""INSERT INTO messages
            (player_id, player_name, player_clan, lobby, message)
            VALUES (?,?,?,?,?)""", msg_data)
        self.conn.commit()
    
    def new_lobby(self, lobby_data:tuple) -> int:
        cur = self.conn.cursor()
        new_id = cur.execute("SELECT id FROM lobbies ORDER BY id DESC LIMIT 1").fetchone()["id"] + 1
        cur.execute("INSERT OR IGNORE INTO lobbies (id,server,game) VALUES (?,?,?)", (new_id,)+lobby_data)
        self.conn.commit()
        return new_id










