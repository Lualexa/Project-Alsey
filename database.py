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

def dict_factory(cursor, row):
    columns = [col[0] for col in cursor.description]
    return {key: value for key, value in zip(columns, row)}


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

    
    def __dict_factory(self, cursor, row):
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

class Pls_name_this_cls_xD:
    def __init__(self) -> None:
        self.conn = sqlite3.connect("data/alsey.data.db")
        self.conn.row_factory = dict_factory
    
    def add_target(self, target:tuple):
        try:
            self.conn.cursor().execute("""INSERT INTO blacklist
                (player_id, known_name, reason)
                VALUES (?,?,?)""", target)
        except sqlite3.Error as err:
            db_log.error(f"Database error caught <add {target}>:  {err}")
            return False, err
        else: self.conn.commit()
        return True, None
    
    def get_target(self, player_id:int=None, *, all:bool=False) -> dict | list:
        try:
            if all: return self.conn.cursor().execute("SELECT * FROM blacklist").fetchall()

            return self.conn.cursor().execute("SELECT * FROM blacklist WHERE player_id = ?", (player_id,)).fetchone()
        except sqlite3.Error as err:
            db_log.error(f"Database error caught <get {player_id}>:  {err}")
    
    def remove_target(self, player_id: int=None, *, all:bool=False):
        try:
            if all: return self.conn.cursor().execute("DELETE FROM blacklist").fetchall()

            self.conn.cursor().execute("DELETE FROM blacklist WHERE player_id = ?", (player_id,))
        except sqlite3.Error as err:
            db_log.error(f"Database error caught <remove {player_id}>:  {err}")
            return False, err
        else: self.conn.commit()
        return True, None
    
    def edit_target(self, player_id:int, info:tuple):
        try:
            self.conn.cursor().execute("UPDATE blacklist SET known_name=?, reason=? WHERE player_id=?", info+(player_id,))
        except sqlite3.Error as err:
            db_log.error(f"Database error caught <edit {player_id}, {info}>:  {err}")
            return False, err
        else: self.conn.commit()
        return True, None
