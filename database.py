import sys, sqlite3, time


def dict_factory(cursor, row):
    columns = [col[0] for col in cursor.description]
    return {key: value for key, value in zip(columns, row)}


class NewConnection:
    def __init__(self, server_id, game_id):
        self.conn = sqlite3.connect("data/alsey.data.db")
        self.conn.row_factory = dict_factory

        # Initialise schema
        with open("schema.sql", "r") as schema:
            self.conn.executescript(schema.read())
        
        # Create new lobby row and store the ID
        cur = self.conn.cursor()
        cur.execute("INSERT OR IGNORE INTO lobbies (server, game) VALUES (?,?)", (server_id, game_id))
        self.db_lobby_id = cur.lastrowid
        self.conn.commit()
        

    def log_msg(self, msg_data:tuple):
        cur = self.conn.cursor()
        cur.execute("""INSERT INTO messages
            (lobby, player_id, player_name, player_clan, message)
            VALUES (?,?,?,?,?)""", (self.db_lobby_id,)+msg_data)
        self.conn.commit()
    











