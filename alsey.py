import time, logging, traceback
from watchers import init_watchers


# Initialise logging
logging.logThreads = False
logging.logAsyncioTasks = False
logging.logMultiprocessing = False
logging.logProcesses = False
logging.basicConfig(filename="logs/alsey.log", filemode="a", encoding="utf-8",
    format="%(asctime)s [%(levelname)s] %(name)s:%(message)s",
    datefmt="%m-%d-%Y %H:%M:%S",
    level=logging.ERROR)



def main():
    log = logging.getLogger("main")
    log.setLevel(logging.DEBUG)

    # Populate server watchers
    global server_watchers
    server_watchers = init_watchers(headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/118.0",
        "Accept": "*/*", "Accept-Language": "en-US,en;q=0.5", "Accept-Encoding": "gzip, deflate, br",
        "Origin": "https://slay.one", "DNT": "1", "Pragma": "no-cache", "Cache-Control": "no-cache"
    })

    # Start the thread controller
    try: thread_controller(log)
    except (KeyboardInterrupt, SystemExit):
        safe_shutdown()
    except Exception as err:
        log.critical(traceback.format_exc())
        print("[CRITICAL EROR] Check Logs\n")
        safe_shutdown()


def thread_controller(log):
    conn = True
    while True:
        for watcher in server_watchers:
            if not watcher.connected:
                if watcher.thread:
                    watcher.thread.join()
                watcher.connect()
                continue
            # TODO: req-games-list

            # Append joined lobbies or terminate failed ones
            for i in range(len(watcher.joining)):
                lobby = watcher.joining.pop(i)
                if not lobby.joined: lobby.disconnect()
                else: watcher.lobbies.append(lobby)
            
            # Terminate disconnected lobbies
            for i, lobby in enumerate(watcher.lobbies):
                if not lobby.connected:
                    lobby.thread.join()
                    watcher.lobbies.pop(i)
                    print("Terminated disconnected lobby")

            # Temporary
            if conn and watcher.region == " EU ":
                conn = False
                watcher.join_lobby("2369")
            watcher.ping()
        
        # TODO: Run database thread

        time.sleep(2.5)


# Safely disconnect all websockets and join threads
def safe_shutdown():
    for watcher in server_watchers:
        watcher.disconnect()




if __name__ == "__main__": main()

