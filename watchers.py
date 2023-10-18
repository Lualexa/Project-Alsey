import time, websocket, traceback, logging
from random import random
from ssl import CERT_NONE
from threading import Thread, Lock

import packets


servers = {" EU ":"54.37.204.175", " NA ":"51.79.86.227", "ASIA":"51.79.251.73"}
def init_watchers(headers): return [Server_Watcher(region, headers=headers) for region in servers]


# =====================================================================================
#    [Master] Server Watcher - Creates lobby watchers to watch a server's lobbies
# =====================================================================================
class Server_Watcher:
    def __init__(self, region:str, headers:dict):
        self.headers = headers
        self.region = region
        self.connected = False

        self.lobbies = []
        self.joining = []
        
        # Functionality
        self.thread = None
        self.pkt_buffer = []
        self.__ws = None
        self.__lock = Lock()
        
        
    def connect(self):
        if self.connected == True:
            return False

        self.__ws = websocket.WebSocketApp(f"wss://{servers[self.region]}:62203/",
            on_open=self.__on_open,
            on_message=self.__on_message,
            on_error=self.__on_error,
            on_close=self.__on_close)

        # Start thread
        self.thread = Thread(target=self.__ws.run_forever, kwargs={"sslopt":{
            "cert_reqs": CERT_NONE, "skip_utf8_validation": True}
            }, daemon=True)
        self.thread.start()
    
    # Create a new thread to join a lobby
    def join_lobby(self, game_id:str):
        lobby = Lobby_Watcher(self.region, game_id, self.headers)
        lobby.connect()
        self.joining.append(lobby)
    
    # For external calls ONLY
    def disconnect(self):
        if self.__ws: self.__ws.close()
        if self.thread: self.thread.join()
    
    def send(self, pkt:str):
        self.__ws.send(pkt)
    
    def ping(self):
        self.send("ping")

    def listen(self) -> str:
        if len(self.pkt_buffer) == 0:
            return None
        with self.__lock:
            pkt = self.pkt_buffer[0]
            self.pkt_buffer.pop(0)
        return pkt

    # WS methods
    def __on_message(self, ws, pkt:str):
        with self.__lock:
            self.pkt_buffer.append(pkt)
        # print(self.region.upper()+ ": " + pkt)

    def __on_error(self, ws, err):
        if type(err) == SystemExit: raise err
        print(f"ERROR: {err}")
        print(traceback.format_exc())
        self.__ws.close()

    def __on_open(self, ws):
        with self.__lock:
            self.connected = True
        print(f" [{self.region}] Connected ".center(100, "="))

    def __on_close(self, ws, code, msg):
        with self.__lock:
            self.connected = False

        # Safely disconnect all lobbies
        for lobby in (self.joining + self.lobbies):
            lobby.disconnect()

        print(f" [{self.region}] Disconnected ".center(100, "="))
        exit(0)






# =====================================================================================
#    [Servant] Lobby Watcher - Spectates a lobby and tracks received packets
# =====================================================================================
class Lobby_Watcher:
    def __init__(self, region:str, lobby:str, headers:dict):
        self.region = region
        self.game_headers = headers
        self.game_id = lobby

        # Info
        self.db_lobby_id = None
        self.players = {}
        self.map = None

        self.connected = False
        self.joined = False

        self.thread = None
        self.__ws = None
        self.__lock = Lock()
        self.__timing = int(50 * random())
        
    def connect(self):
        if self.connected == True:
            return False

        # websocket.enableTrace(True)
        self.__ws = websocket.WebSocketApp(f"wss://{servers[self.region]}:62203/",
            header=self.game_headers,
            on_open=self.__on_open,
            on_message=self.__on_message,
            on_error=self.__on_error,
            on_close=self.__on_close)

        # Start thread
        self.thread = Thread(target=self.__ws.run_forever, kwargs={ "sslopt":{
            "cert_reqs": CERT_NONE, "skip_utf8_validation": True}}, daemon=True)
        self.thread.start()
    
    def disconnect(self):
        if self.__ws:
            self.__ws.close()
            if not self.joined:
                print(f" [{self.region}] Failed joining {self.game_id} ".center(100, "-"))
        if self.thread: self.thread.join()

    def is_connected(self) -> bool:
        return self.connected
    
    def send(self, pkt:str):
        self.__ws.send(pkt)
    

    # WS methods
    def __on_message(self, ws, pkt:str):
        if pkt[:4] == "init":
            init_data = packets.init(pkt)
            # Load new player list
            self.players = {player["in_lobby_id"]:{
                "user_id": player["user_id"],
                "name": player["name"],
                "clan": player["clan"]
            } for player in init_data["players"]}
            self.joined = True
            return
        
        if pkt.split("$", 1)[0] not in ["upd", "chat", "nP", "Pl", "kick"]:
            return

        pkt = pkt.split("$")
        if pkt[0] == "upd":
            if (tick := int(pkt[1])) % 50 == self.__timing and tick > 0:
                self.__ws.send("ping")
        elif pkt[0] == "chat":
            chat = packets.chat(pkt)
            # TODO: Log in the database
            # print("["+self.region+"] <"+self.players[chat['uid']]['name']+">: "+chat["msg"])
        elif pkt[0] == "nP":
            self.players[pkt[1]] = {
                "user_id": int(pkt[16]), "name": pkt[4], "clan": pkt[11]
            }
        elif pkt[0] == "pL":
            del self.players[pkt[1]]            
        elif pkt[0] == "kick":
            print("kicked")
            self.__ws.close()


    def __on_error(self, ws, err):
        if type(err) == SystemExit: raise err
        print(f"ERROR: {err}")
        print(traceback.format_exc())
        self.__ws.close()

    def __on_open(self, ws):
        with self.__lock: self.connected = True
        self.send("join-game$"+self.game_id)
        print(f" [{self.region}] Joining Lobby {self.game_id} ".center(100, "-"))
        # Create new lobby entry in the database and save the ID

    def __on_close(self, ws, code, msg):
        if not self.joined:
            print(f" [{self.region}] {self.game_id} Disconnected ! ".center(100, "-"))
        with self.__lock: self.connected = False
        exit(0)

