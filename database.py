import sys, sqlite3, time



# Initialise the database schema
def initialise():
    conn = sqlite3.connect("data/alsey.data.db")
    with open("schema.sql", "r") as schema:
        conn.executescript(schema.read())


# Database connection class (not to be shared by threads)
class NewConnection:
    def __init__(self, server_id:int, game_id:int):
        self.conn = sqlite3.connect("data/alsey.data.db")
        self.conn.row_factory = self.__dict_factory
        
        # Create new lobby row and store the ID
        cur = self.conn.cursor()
        cur.execute("INSERT OR IGNORE INTO lobbies (server, game) VALUES (?,?)", (server_id, game_id))
        self.db_lobby_id = cur.lastrowid
        self.conn.commit()
    
    def __dict_factory(cursor, row):
        columns = [col[0] for col in cursor.description]
        return {key: value for key, value in zip(columns, row)}
        

    def log_msg(self, player, msg:str):
        if not player:
            # TODO: log this instead
            raise ValueError
        
        cur = self.conn.cursor()
        cur.execute("""INSERT INTO messages
            (lobby, player_id, player_name, player_clan, message)
            VALUES (?,?,?,?,?)""", (self.db_lobby_id,)+player+(msg,))
        self.conn.commit()
    











