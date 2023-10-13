import time


# Populate server watchers
from watchers import init_watchers
server_watchers = init_watchers()


def thread_controller():
    while True:
        for watcher in server_watchers:
            if not watcher.connected:
                if watcher.thread:
                    watcher.thread.join()
                watcher.connect()
                continue
            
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

    