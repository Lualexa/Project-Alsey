import sqlite3, logging



# Initialise the database schema
def initialise():
    global db_log
    db_log = logging.getLogger("database")
    db_log.setLevel(logging.DEBUG)
    
    try:
        with open("schema.sql", "r") as schema:
            sqlite3.connect("data/alsey.data.db").executescript(schema.read())
    except (sqlite3.Error, FileNotFoundError) as err:
        db_log.critical(f"Database failed to start: {err}")
        return False
    return True



# Database connection class (not to be shared by threads)
class NewConnection:
    def __init__(self, server_id:int, game_id:int):
        self.conn = sqlite3.connect("data/alsey.data.db")
        self.conn.row_factory = self.__dict_factory
        
        # Create new lobby row and store the ID
        try:
            cur = self.conn.cursor()
            cur.execute("INSERT INTO lobbies (server, game) VALUES (?,?)", (server_id, game_id))
            self.db_lobby_id = cur.lastrowid
        except sqlite3.Error as err:
            db_log.error(f"Failed to connect to DB <{server_id}, {game_id}>:  {err}")
            self.conn.close()
            self.conn = None
        else: self.conn.commit()

    
    def __dict_factory(cursor, row):
        columns = [col[0] for col in cursor.description]
        return {key: value for key, value in zip(columns, row)}
        

    def log_msg(self, player, msg:str):
        if not player:
            db_log.warning(f"Player info missing, msg: <{msg}>")
            return
        
        try:
            self.conn.cursor().execute("""INSERT INTO messages
                (lobby, player_id, player_name, player_clan, message)
                VALUES (?,?,?,?,?)""", (self.db_lobby_id,)+player+(msg,))
        except sqlite3.Error as err:
            db_log.error(f"Database error caught <{player}, {msg}>:  {err}")
        else: self.conn.commit()
    











