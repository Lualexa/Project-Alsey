import websocket, time, argparse
from threading import Thread, Lock


regions = {"eu":"54.37.204.175", "na":"51.79.86.227", "asia":"51.79.251.73"}
master_threads = []
lobby_threads = []


def main(args):
    # Run server watchers and run a while loop to check if they are connected
    pass
    





# Master keep alive thread - Keeps every websocket alive
def master_keep_alive(ws):
    while True:
        time.sleep(3)
        try:
            # Ping every single websocket
            pass
        except websocket._exceptions.WebSocketConnectionClosedException:
            break
    exit(0)





if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-t", "--trace", help="Enable WS tracing", action="store_true")
    main(parser.parse_args())