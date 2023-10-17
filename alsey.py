import time


# Populate server watchers
from watchers import init_watchers
server_watchers = init_watchers(headers={
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/118.0",
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate, br",
    "Origin": "https://slay.one",
    "DNT": "1",
    "Pragma": "no-cache",
    "Cache-Control": "no-cache"
})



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
                watcher.join_lobby("2362")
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

