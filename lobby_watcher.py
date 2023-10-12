import time, websocket
from ssl import CERT_NONE
from threading import Thread


class ULC_Client:
    def __init__(self, server:str, debug:bool):
        self.server = server
        self.debug = debug
        self.connected = False
        self.thread = None

        self.__ws = None
        self.__lock = Lock()
        
        
    def connect(self):
        if self.connected == True:
            return False

        if self.debug: self.__ws.enableTrace()
        self.__ws = websocket.WebSocketApp(f"wss://{server}:62203/",
            on_open=self.__on_open,
            on_message=self.__on_message,
            on_error=self.__on_error,
            on_close=self.__on_close)

        # Start thread
        self.thread = Thread(target=self.__ws.run_forever, kwargs={sslopt:{"cert_reqs": CERT_NONE}}, daemon=True)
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
