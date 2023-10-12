import websocket, time, argparse
from threading import Thread, Lock
from server_watcher import Server_Watcher, regions



def main(args):
    # Populate server watchers
    server_watchers = [Server_Watcher(reg) for reg in regions]

    while True:
        for watcher in server_watchers:
            if not watcher.connected:
                watcher.connect()
                continue
            
            # Ping the watcher and all of its servants
            watcher.ping()
        time.sleep(3)



if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-t", "--trace", help="Enable WS tracing", action="store_true")
    main(parser.parse_args())