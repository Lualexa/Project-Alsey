import time, logging, traceback
from watchers import init_watchers

import database
from sqlite3 import Error as Sqlite3Error


logging.logThreads = False
logging.logAsyncioTasks = False
logging.logMultiprocessing = False
logging.logProcesses = False

# Initialise root logger
logging.basicConfig(level=logging.ERROR,
    format="%(asctime)s [%(levelname)s] [%(name)s]: %(message)s",
    datefmt="%m-%d-%Y %H:%M:%S",
    handlers=[logging.StreamHandler(),
        logging.FileHandler("logs/alsey.log", mode="a", encoding="utf-8")
    ])



def main():
    log = logging.getLogger("main")
    log.setLevel(logging.DEBUG)

    # Initialise database
    try: database.initialise()
    except (Sqlite3Error, FileNotFoundError) as err:
        log.critical(f"Database error: {err}")
        exit(1)

    # Populate server watchers
    global server_watchers
    server_watchers = init_watchers()

    # Start the thread controller
    try: thread_controller(log)
    except (KeyboardInterrupt, SystemExit):
        safe_shutdown()
    except Exception as err:
        log.critical(traceback.format_exc())
        safe_shutdown()


# Handles control of all regions (infinite loop)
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
                if not lobby.has_joined(): lobby.disconnect()
                else: watcher.lobbies.append(lobby)
            
            # Terminate disconnected lobbies
            for i, lobby in enumerate(watcher.lobbies):
                if not lobby.connected:
                    lobby.thread.join()
                    watcher.lobbies.pop(i)

            # Temporary
            if conn and watcher.server == 0:
                conn = False
                watcher.join_lobby("2860")
            watcher.ping()
        
        # TODO: Run database thread

        time.sleep(2.5)


# Safely disconnect all websockets and join threads
def safe_shutdown():
    for watcher in server_watchers:
        watcher.disconnect()




if __name__ == "__main__": main()

