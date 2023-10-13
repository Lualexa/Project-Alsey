import time, websocket
from ssl import CERT_NONE
from threading import Thread, Lock


servers = {"eu":"54.37.204.175", "na":"51.79.86.227", "asia":"51.79.251.73"}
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
    def join_lobby(self):
        pass
    
    def disconnect(self):
        self.__ws.close()
    
    def send(self, pkt:str):
        self.__ws.send(pkt)
    
    # Propagate ping to each lobby WS
    def ping(self):
        self.send("ping")
        for lobby_ws in self.lobbies:
            lobby_ws.send("ping")

    def listen(self) -> str:
        if len(self.pkt_buffer) == 0:
            return None
        with self.__lock:
            pkt = self.pkt_buffer[0]
            self.pkt_buffer.pop(0)
        return pkt
    
    def execute(self, cmd:str, delay=0.1, timeout=0.5) -> str:
        self.send(cmd)
        while time.sleep(delay) == None: # (identical to "while True" but calls sleep)
            if (resp := self.listen()):
                return resp
            elif (timeout := timeout - delay) < 0:
                raise websocket.WebSocketTimeoutException("Command timed out")
    

    # WS methods
    def __on_message(self, ws, pkt:str):
        with self.__lock:
            self.pkt_buffer.append(pkt)
        print(self.region.upper()+ ": " + pkt)

    def __on_error(self, ws, err):
        raise err

    def __on_open(self, ws):
        with self.__lock:
            self.connected = True
        print(f" {self.region.upper()} Connected ".center(100, "="))

    def __on_close(self, ws, code, msg):
        with self.__lock:
            self.connected = False

        # Safely disconnect all lobbies
        for client in self.lobbies:
            client.disconnect()
            client.thread.join()

        print(f" {self.region.upper()} Disconnected ".center(100, "="))
        exit(0)






# =====================================================================================
#    [Servant] Lobby Watcher - Spectates a lobby and tracks received packets
# =====================================================================================
class Lobby_Watcher:
    def __init__(self, server:str):
        self.server = server
        self.connected = False
        self.thread = None

        self.__ws = None
        self.__lock = Lock()
        
        
    def connect(self):
        if self.connected == True:
            return False

        self.__ws = websocket.WebSocketApp(f"wss://{self.server}:62203/",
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
        # Parse packet
        pass

    def __on_error(self, ws, err):
        raise err

    def __on_open(self, ws):
        with self.__lock:
            self.connected = True

    def __on_close(self, ws, code, msg):
        with self.__lock:
            self.connected = False
        exit(0)
