import sqlite3, logging, json
from typing import Union

# Database dict factory
def dict_factory(cur, row):
    columns = [col[0] for col in cur.description]
    return {key: value for key, value in zip(columns, row)}

# Database logger
db_log = logging.getLogger("database")
db_log.setLevel(logging.DEBUG)


# Initialise the database schema
def initialise():
    try:
        with open("database/data.schema.sql", "r") as data_schema:
            sqlite3.connect("database/db/alsey.data.db").executescript(data_schema.read())
        with open("database/blacklist.schema.sql", "r") as blacklist_schema:
            sqlite3.connect("database/db/alsey.blacklist.db").executescript(blacklist_schema.read())
    except (sqlite3.Error, FileNotFoundError) as err:
        db_log.critical(f"Database failed to start: {err}")
        return False
    return True

# Format and log database errors
def on_error(func_name, err):
    db_log.error(f"Database error <{func_name}>:  {err}")



# ==================================================================================
#          Lobby Database connection class (not to be shared by threads)
# ==================================================================================
class NewDataConnection:
    def __init__(self, server_id:int, game_id:int):
        self.conn = sqlite3.connect("database/db/alsey.data.db")
        self.conn.row_factory = dict_factory
        
        try: # Create new lobby row and store its ID
            cur = self.conn.cursor()
            cur.execute("INSERT INTO lobbies (server, game) VALUES (?,?)", (server_id, game_id))
            self.db_lobby_id = cur.lastrowid
        except sqlite3.Error as err:
            db_log.error(f"Failed to connect to DB <{server_id}, {game_id}>:  {err}")
            self.conn.close()
            self.conn = None
        else: self.conn.commit()


    # log a new lobby chat message
    def log_msg(self, player, msg:str):
        if not player: return db_log.warning(f"Player info missing, msg: <{msg}>")
        try: self.conn.cursor().execute("""INSERT INTO messages
            (lobby, player_id, player_name, player_clan, message)
            VALUES (?,?,?,?,?)""", (self.db_lobby_id,)+player+(msg,))
        except sqlite3.Error as err: on_error("log_msg", err)
        else: self.conn.commit()
    

# ==================================================================================
#                  New connection for the blacklist lookup
# ==================================================================================
class NewBlacklistConnection:
    def __init__(self) -> None:
        self.conn = sqlite3.connect("database/db/alsey.blacklist.db")
        self.conn.row_factory = dict_factory

    # Add a new target to the blacklist
    def add_target(self, target:tuple):
        try: self.conn.cursor().execute("""INSERT INTO blacklist
            (player_id, name, reason) VALUES (?,?,?)""", target)
        except sqlite3.IntegrityError as err: return False
        except sqlite3.Error as err: on_error("add_target", err)
        else: eself.conn.commit()
        return True

    # Check if a player is a target
    def is_target(self, player_id:int=None) -> bool:
        try: return bool(self.conn.cursor().execute(
            "SELECT 1 FROM blacklist WHERE player_id = ?", (player_id,)).fetchone())
        except sqlite3.Error as err: on_error("is_target", err)

    # Get target info
    def get_target(self, player_id:int=None, *, all:bool=False):
        try: return self.conn.cursor().execute("SELECT * FROM blacklist WHERE player_id = ?", (player_id,)).fetchone()
        except sqlite3.Error as err: on_error("get_target", err)

    # Dump all targets
    def dump_targets(self):
        try: return self.conn.cursor().execute("SELECT * FROM blacklist").fetchall()
        except sqlite3.Error as err: on_error("dump_targets", err)
    
    # Remove a player from the blacklist
    def remove_target(self, player_id: int=None):
        try: self.conn.cursor().execute("DELETE FROM blacklist WHERE player_id = ?", (player_id,))
        except sqlite3.Error as err: on_error("remove_target", err)
        else: self.conn.commit()
        return True
    
    # Edit target info
    def edit_target(self, player_id:int, name:str, reason:str):
        updated_fields, data = ("", ())
        if name: updated_fields, data = updated_fields+"name=?, ", data+(name,)
        if reason: updated_fields, data = updated_fields+"reason=?", data+(reason,)
        if not updated_fields: return False

        # NEVER EVER EVER EVER inject data into an SQL query using the method I did here (SQL injection attacks)
        try: self.conn.cursor().execute(f"UPDATE blacklist SET {updated_fields} WHERE player_id=?", data+(player_id,))
        except sqlite3.Error as err: return on_error("edit_target", err)
        else: self.conn.commit()
        return True
    
    def set_notif_channel(self, channel_id:int):
        def __write():
            nonlocal notif
            with open("database/notif.json", "w") as file:
                file.write(json.dumps(notif))

        with open("database/notif.json", "r") as file:
            notif: dict[str, Union[list, dict]] = json.loads(file.read())

        for i, cid in enumerate(notif["channels"]):
            if cid == channel_id:
                del notif["channels"][i]
                __write()
                return 0
        
        notif["channels"].append(channel_id)
        __write()
        return 1
    
    def get_notif_channels(self):
        with open("database/notif.json", "r") as file:
            return (thingy for thingy in json.loads(file.read()).values())
    
    def update_notif(self, channels, record):
        with open("database/notif.json", "w") as file:
            file.write(json.dumps({"channels": channels, "record": record}))

# ==================================================================================
#           READ-ONLY class for analysis on the main database (Discord)
# ==================================================================================
class NewAnalysisConnection:
    def __init__(self) -> None:
        self.conn = sqlite3.connect("database/db/alsey.blacklist.db")
        self.conn.row_factory = dict_factory
    
    # TODO: Analysis commands go here