import time, logging, traceback
from watchers import init_watchers

import database
import dc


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

    # Exit if database fails initialisation
    if not database.initialise(): exit(1)

    # Populate server watchers
    global server_watchers
    server_watchers = init_watchers()

    # Run the discord bot
    global discord_bot
    try: discord_bot = dc.init_bot(server_watchers)
    except FileNotFoundError:
        dc.log.critical("Discord token file not found")
        exit(1)
    else: discord_bot.run()

    # Start the thread controller
    try: thread_controller(log)
    except (KeyboardInterrupt, SystemExit):
        safe_shutdown()
    except Exception as err:
        log.critical(traceback.format_exc())
        safe_shutdown()


# Handles control of all regions (infinite loop)
def thread_controller(log):
    gL_interval = 0
    while True:
        # for watcher in server_watchers:
        #     # Check if watcher is connected
        #     if not watcher.connected:
        #         if watcher.thread:
        #             watcher.thread.join()
        #         watcher.connect()
        #         continue
            
        #     # Look for any lobbies to terminate
        #     terminated = []
        #     for lobby in watcher.lobbies.values():
        #         if not lobby.has_joined():
        #             lobby.disconnect()
        #             terminated.append(lobby.game_id)
        #         elif not lobby.connected:
        #             if lobby.timeout > 0:
        #                 lobby.timeout -= 1
        #                 continue
                    
        #             lobby.thread.join()
        #             terminated.append(lobby.game_id)
            
        #     # Delete terminated lobbies
        #     for lobby_id in terminated:
        #         del watcher.lobbies[lobby_id]

        #     # Join lobbies in the game list
        #     if gL_interval == 0:
        #         for game in watcher.get_game_list():
        #             if game["id"] not in watcher.lobbies:
        #                 watcher.join_lobby(game["id"])

        #     # Ping server
        #     watcher.send("ping")
            
        #     if (gL_interval := gL_interval+1) > 4:
        #         gL_interval = 0

        # # Ping delay
        time.sleep(2.5)


# Safely end all threads
def safe_shutdown():
    for watcher in server_watchers:
        watcher.disconnect()
    
    discord_bot.close()


if __name__ == "__main__": main()

