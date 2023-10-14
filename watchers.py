import time, websocket, packets
from random import random
from ssl import CERT_NONE
from threading import Thread, Lock


servers = {" EU ":"54.37.204.175", " NA ":"51.79.86.227", "ASIA":"51.79.251.73"}
def init_watchers(): return [Server_Watcher(region) for region in servers]


# =====================================================================================
#    [Master] Server Watcher - Creates lobby watchers to watch a server's lobbies
# =====================================================================================
class Server_Watcher:
    def __init__(self, region:str):
        self.region = region
        self.lobbies = []
        self.connected = False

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
        self.thread = Thread(target=self.__ws.run_forever, kwargs={ "sslopt":{
            "cert_reqs": CERT_NONE, "skip_utf8_validation": True}}, daemon=True)
        self.thread.start()
    
    # Create a new thread to join a lobby
    def join_lobby(self, game_id:str):
        lobby = Lobby_Watcher(self.region, game_id)
        lobby.connect()
        self.lobbies.append(lobby)
    
    def disconnect(self):
        self.__ws.close()
    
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
        raise err

    def __on_open(self, ws):
        with self.__lock:
            self.connected = True
        print(f" [{self.region}] Connected ".center(100, "="))

    def __on_close(self, ws, code, msg):
        with self.__lock:
            self.connected = False

        # Safely disconnect all lobbies
        for client in self.lobbies:
            client.disconnect()
            client.thread.join()

        print(f" [{self.region}] Disconnected ".center(100, "="))
        exit(0)






# =====================================================================================
#    [Servant] Lobby Watcher - Spectates a lobby and tracks received packets
# =====================================================================================
class Lobby_Watcher:
    def __init__(self, region:str, lobby:str):
        self.region = region
        self.game_id = lobby

        # Info
        self.db_lobby_id = None
        self.players = {}
        self.map = None

        self.connected = False
        self.thread = None
        self.__ws = None
        self.__lock = Lock()
        self.__timing = int(50 * random())
        print(self.__timing)
        
    def connect(self):
        if self.connected == True:
            return False

        self.__ws = websocket.WebSocketApp(f"wss://{servers[self.region]}:62203/",
            on_open=self.__on_open,
            on_message=self.__on_message,
            on_error=self.__on_error,
            on_close=self.__on_close)

        # Start thread
        self.thread = Thread(target=self.__ws.run_forever, kwargs={ "sslopt":{
            "cert_reqs": CERT_NONE, "skip_utf8_validation": True}}, daemon=True)
        self.thread.start()
    
    def disconnect(self):
        self.__ws.close()

    def is_connected(self) -> bool:
        return self.connected
    
    def send(self, pkt:str):
        self.__ws.send(pkt)
    
    def ping(self):
        self.__ws.send("ping")
    

    # WS methods
    def __on_message(self, ws, pkt:str):
        if pkt.startswith("upd"):
            if (tick := packets.upd(pkt)) % 50 == self.__timing and tick > 0:
                self.ping()
        elif pkt.startswith("chat"):
            chat = packets.chat(pkt)
            # TODO: Log in the database
            # print("["+self.region+"] <"+self.players[chat['uid']]['name']+">: "+chat["msg"])
        elif pkt.startswith("nP"):
            new_player = packets.nP(pkt)
            print("Player "+new_player['name']+" joined")
            self.players[new_player["in_lobby_id"]] = {
                "user_id": new_player["user_id"],
                "name": new_player["name"],
                "clan": new_player["clan"]
            }
        elif pkt.startswith("pL"):
            left_id = packets.pL(pkt)
            print("Player "+self.players[left_id]['name']+" left")
            del self.players[left_id]
        elif pkt.startswith("init"):
            init_data = packets.init(pkt)
            # Load new player list
            self.players = {player["in_lobby_id"]:{
                "user_id": player["user_id"],
                "name": player["name"],
                "clan": player["clan"]
            } for player in init_data["players"]}
            print(self.players)
            
        elif pkt.startswith("kick"):
            print("kicked")
            self.disconnect()


    def __on_error(self, ws, err):
        print("ERROR: "+err)
        self.disconnect()

    def __on_open(self, ws):
        with self.__lock: self.connected = True
        self.send("join-game$"+self.game_id)
        print(F" [{self.region}] Joined Lobby {self.game_id} ".center(100, "-"))
        # Create new lobby entry in the database and save the ID

    def __on_close(self, ws, code, msg):
        with self.__lock: self.connected = False
        print("Disconnected")
        exit(0)
