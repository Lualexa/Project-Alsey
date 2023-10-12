import websocket, time
from threading import Thread, Lock
from server_watcher import Server_Watcher, regions


# Populate server watchers
server_watchers = [Server_Watcher(reg) for reg in regions]


def thread_controller():
    while True:
        for watcher in server_watchers:
            if not watcher.connected:
                if watcher.thread: watcher.thread.join()
                watcher.connect()
                continue
            
            # Ping the watcher and all of its servants
            watcher.ping()
        time.sleep(3)


def safe_shutdown():
    for watcher in server_watchers:
        watcher.disconnect()
        watcher.thread.join()


if __name__ == "__main__":
    try: thread_controller()
    except KeyboardInterrupt:
        safe_shutdown()
    except Exception as e:
        safe_shutdown()
        raise e

    