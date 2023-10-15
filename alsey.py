import time


# Populate server watchers
from watchers import init_watchers
server_watchers = init_watchers()


def thread_controller():
    conn = True
    while True:
        for watcher in server_watchers:
            if not watcher.connected:
                if watcher.thread:
                    watcher.thread.join()
                watcher.connect()
                continue
            # TODO: req-games-list

            # Temporary
            if conn and watcher.region == " EU ":
                conn = False
                watcher.join_lobby("1657")
            watcher.ping()
        
        # TODO: Run database thread

        time.sleep(2.5)


def safe_shutdown():
    for watcher in server_watchers:
        watcher.disconnect()
        watcher.thread.join()


if __name__ == "__main__":
    try: thread_controller()
    except KeyboardInterrupt:
        safe_shutdown()
    except Exception as e:
        print("Uncaught Exception, shutting down ...")
        safe_shutdown()
        raise e

