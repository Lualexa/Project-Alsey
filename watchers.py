import time, websocket
from ssl import CERT_NONE
from threading import Thread, Lock

import packets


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
        self.thread = Thread(target=self.__ws.run_forever, kwargs={"sslopt":{"cert_reqs": CERT_NONE}}, daemon=True)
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
    
    # Propagate ping to each lobby WS
    def ping(self):
        self.send("ping")
        for lobby_ws in self.lobbies:
            if lobby_ws.connected: lobby_ws.send("ping")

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
        
        
    def connect(self):
        if self.connected == True:
            return False

        self.__ws = websocket.WebSocketApp(f"wss://{servers[self.region]}:62203/",
            on_open=self.__on_open,
            on_message=self.__on_message,
            on_error=self.__on_error,
            on_close=self.__on_close)

        # Start thread
        self.thread = Thread(target=self.__ws.run_forever, kwargs={"sslopt":{"cert_reqs": CERT_NONE}}, daemon=True)
        self.thread.start()
    
    def disconnect(self):
        self.__ws.close()

    def is_connected(self) -> bool:
        return self.connected
    
    def send(self, pkt:str):
        self.__ws.send(pkt)
    

    # WS methods
    def __on_message(self, ws, pkt:str):
        if pkt.startswith("chat"):
            print(pkt)
            chat = packets.chat(pkt)
            # TODO: Log in the database
            print(f"[{self.region}] <{chat['uid']}>: {chat['msg']}")
        elif pkt.startswith("nP"):
            new_player = packets.nP(pkt)
            self.players[new_player["lobby_id"]] = new_player
        elif pkt.startswith("pL"):
            del self.players[packets.pL(pkt)]
        elif pkt.startswith("init"):
            # TODO: Write initialisation stuff first
            print("JOINED LOBBY")
            pass
        elif pkt.startswith("kick"):
            self.disconnect()


    def __on_error(self, ws, err):
        print(err)
        self.disconnect()

    def __on_open(self, ws):
        with self.__lock: self.connected = True
        # Create new lobby entry in the database and save the ID
        print(f"connected aaaa {self.game_id}")

        self.send("join-game$"+self.game_id)

    def __on_close(self, ws, code, msg):
        with self.__lock: self.connected = False
        print("DISCOO NECTED")
        exit(0)
