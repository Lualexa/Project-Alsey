import websocket, traceback, logging
from time import sleep
from random import random
from ssl import CERT_NONE
from threading import Thread, Lock
from queue import Queue

from database import db_handling
import packets

# Lobby client header
lobby_client_header = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
    "Accept": "*/*", "Accept-Language": "en-US,en;q=0.5", "Accept-Encoding": "gzip, deflate, br",
    "Origin": "https://slay.one", "DNT": "1", "Pragma": "no-cache", "Cache-Control": "no-cache"
}

# Slay.one servers
regions = ("EU", "NA", "AS")
servers = ("54.37.204.175","51.79.86.227","51.79.251.73")

# Generate initial watcher classes
def init_watchers(): return [Server_Watcher(i) for i in range(len(servers))]

# Set default websocket timeout (VERY IMPORTANT)
def set_global_timeout(t): 
    websocket.setdefaulttimeout(t)
    return websocket.getdefaulttimeout()

# Blacklisted notification queue
blacklist_notifs = Queue(maxsize=20)




# =====================================================================================
#    [Master] Server Watcher - Creates lobby watchers to watch a server's lobbies
# =====================================================================================
class Server_Watcher:
    def __init__(self, server:int):
        self.server = server
        self.connected = False
        self.region = regions[self.server]
        
        # Functionality
        self.lobbies = {}
        self.thread = None
        self.pkt_buffer = []
        self.close_reason = None
        self.__ws = None
        self.__lock = Lock()

        # Create a new logger
        self.log = logging.getLogger(self.region)
        self.log.setLevel(logging.DEBUG)
        
        
    def connect(self):
        if self.connected == True:
            return False

        self.__ws = websocket.WebSocketApp(f"wss://{servers[self.server]}:62203/",
            on_open=self.__on_open,
            on_message=self.__on_message,
            on_error=self.__on_error,
            on_close=self.__on_close)

        # Start thread
        self.thread = Thread(target=self.__ws.run_forever, kwargs={"sslopt":{
            "cert_reqs": CERT_NONE, "skip_utf8_validation": True}
            }, daemon=True)
        self.thread.start()
    
    
    def disconnect(self, inner_call:bool=False, reason:str=None):
        if self.__ws:
            self.close_reason = reason
            self.__ws.close()
        if not inner_call and self.thread: self.thread.join()
    
    # Create a new thread to join a lobby
    def join_lobby(self, game_id:str):
        lobby = Lobby_Watcher(self.server, game_id, self.log)
        lobby.connect()
        self.lobbies[game_id] = lobby

    def send(self, pkt:str):
        self.__ws.send(pkt)

    # Return any packets in pkt_buffer or None
    def listen(self) -> str:
        if len(self.pkt_buffer) == 0:
            return None
        with self.__lock:
            pkt = self.pkt_buffer[0]
            self.pkt_buffer.pop(0)
        return pkt
    
    # Request and return the gamelist
    def get_game_list(self, delay=0.01, timeout=0.3):
        if not self.connected: return []
        self.send("req-games-list")
        while sleep(delay) == None: # (identical to "while True" but calls sleep)
            if (resp := self.listen()) and resp[:2] == "gL":
                return packets.gL(resp)
            elif (timeout := timeout - delay) < 0:
                self.log.warning("Requesting gL timed out")
                return []

    # ===============================================================
    #                     WebSocket methods
    # ===============================================================
    def __on_message(self, ws, pkt:str):
        with self.__lock: self.pkt_buffer.append(pkt)

    def __on_error(self, ws, err):
        try: raise err
        except (SystemExit): raise err
        except (ConnectionAbortedError, ConnectionResetError, OSError):
            self.disconnect(inner_call=True, reason="Network unreachable")
        except (websocket.WebSocketTimeoutException) as err:
            self.disconnect(inner_call=True, reason="Connecting timed out")
        except (websocket.WebSocketException) as err:
            self.log.error(f"Websocket Exception: {traceback.format_exc()}")
            self.disconnect(inner_call=True, reason="Websocket error")
        except: 
            self.log.error(f"Unhandled Error: {traceback.format_exc()}")
            self.disconnect(inner_call=True, reason=str(err))

    def __on_open(self, ws):
        with self.__lock: self.connected = True
        self.log.info("Watcher connected")

    def __on_close(self, ws, code, reason):
        with self.__lock: self.connected = False
        self.log.info("Watcher disconnected"+ (": "+reason if reason else ""))
        exit(0)





# =====================================================================================
#    [Servant] Lobby Watcher - Spectates a lobby and tracks received packets
# =====================================================================================
class Lobby_Watcher:
    def __init__(self, server:int, game_id:int, logger):
        # General
        self.server = server
        self.game_id = game_id
        self.connected = False
        self.term_timeout = 0

        # Lobby info
        self.mode = None
        self.players = {}

        # Functionality
        self.log = logger
        self.thread = None
        self.data = None
        self.blacklist = None
        self.close_reason = None

        # Private
        self.__ws = None
        self.__lock = Lock()
        self.__timing = int(50 * random())
        

    def connect(self):
        if self.connected == True:
            return False
        self.__ws = websocket.WebSocketApp(f"wss://{servers[self.server]}:62203/",
            header=lobby_client_header,
            on_open=self.__on_open,
            on_message=self.__on_message,
            on_error=self.__on_error,
            on_close=self.__on_close)

        # Start thread
        self.thread = Thread(target=self.__ws.run_forever, kwargs={"sslopt":{
            "cert_reqs": CERT_NONE, "skip_utf8_validation": True}}, daemon=True)
        self.thread.start()
    
    # Handle init packets and initialise database conn
    def handle_join(self, init):
        if not self.data: # Open a database connection if one does not exist
            self.data = db_handling.NewDataConnection(self.server, self.game_id)
            if not self.data.conn: self.disconnect(inner_call=True, reason="Database conn issues")
        
        if not self.blacklist: # Blacklist connection
            self.blacklist = db_handling.NewBlacklistConnection()
            if not self.blacklist.conn: self.disconnect(inner_call=True, reason="Blacklist conn issues")
        
        self.players = {} # Initialise players
        self.mode = init["game_type_id"]
        for player in init["players"]:
            pid, user_id = player["in_lobby_id"], id_int(player["user_id"])
            self.players[pid] = (user_id, player["name"], player["clan"])
            # Check if player is in the blacklist
            if is_player(user_id) and self.blacklist.is_target(user_id):
                blacklist_notifs.put(self.players[pid] + (self.server, self.game_id, self.mode))
    
    # Check if the lobby has fully joined
    def has_joined(self) -> bool:
        return bool(self.data)

    # Disconnect the lobby
    def disconnect(self, inner_call:bool=False, reason:str=None):
        if self.__ws:
            self.close_reason = reason
            self.__ws.close()
        if not inner_call and self.thread: self.thread.join()

    def send(self, pkt:str):
        self.__ws.send(pkt)
    
    # Format msg including the game_id (for logging)
    def log_fmt(self, msg:str) -> str:
        return "<" + str(self.game_id) + "> " + msg
    
    # Check if there are any human players in this lobby
    def has_players(self) -> bool:
        for player in self.players.values():
            if is_player(player[0]) != 0: return True
        return False
    

    # ===============================================================
    #                     WebSocket methods
    # ===============================================================
    def __on_message(self, ws, pkt:str):
        if pkt[:4] == "init": # Handle init packets
            return self.handle_join(packets.init(pkt))
        elif pkt.split("$", 1)[0] not in ["upd", "chat", "nP", "pL"]:
            return # Ignore packets that are not needed

        # Handle packets in order of common to uncommon
        pkt = pkt.split("$") 
        if pkt[0] == "upd": # UPDATE
            if (tick := int(pkt[1])) < 0 and not self.has_players():
                self.term_timeout = 10
                self.disconnect(inner_call=True, reason="No players")
            elif tick % 50 == self.__timing: self.__ws.send("ping")
        elif pkt[0] == "chat": # CHAT
            self.data.log_msg(self.players.get(pkt[1]), pkt[2])
        elif pkt[0] == "nP": # NEW PLAYER
            self.players[pkt[1]] = ((player_id:=id_int(pkt[16])), pkt[4], pkt[11])
            if is_player(player_id) and self.blacklist.is_target(player_id):
                blacklist_notifs.put(self.players[pkt[1]] + (self.server, self.game_id, self.mode))
        elif pkt[0] == "pL": # PLAYER LEFT
            del self.players[pkt[1]]

    def __on_error(self, ws, err):
        try: raise err
        except (SystemExit): raise err
        except (ConnectionAbortedError, ConnectionResetError, OSError):
            self.disconnect(inner_call=True, reason="Network unreachable")
        except (websocket.WebSocketTimeoutException) as err:
            self.disconnect(inner_call=True, reason="Connecting timed out")
        except (websocket.WebSocketException) as err:
            self.log.error(f"Websocket Exception: {self.log_fmt(traceback.format_exc())}")
            self.disconnect(inner_call=True, reason="Websocket error")
        except: 
            self.log.error(f"Unhandled Error: {self.log_fmt(traceback.format_exc())}")
            self.disconnect(inner_call=True, reason=str(err))
        
    def __on_open(self, ws):
        with self.__lock: self.connected = True
        self.send(f"join-game${self.game_id}")
        self.log.info(self.log_fmt("Joining Lobby"))

    def __on_close(self, ws, code, msg):
        reason = self.close_reason
        self.log.info(self.log_fmt("Lobby Disconnected"+ (": "+reason if reason else "")))
        with self.__lock:
            self.connected = False
            if self.has_joined():
                self.data.conn.close()
            exit(0)



def is_player(player_id) -> bool:
    return player_id != 0

# Used because the id can be "undefined"
def id_int(id_str:str) -> int:
    if id_str.isdigit():
        return int(id_str)
    else: return -1