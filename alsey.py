import time, logging, traceback, argparse, threading

from watchers import init_watchers, set_global_timeout, blacklist_notifs
from discordbot import dc_handling as dc
from database import db_handling as db

logging.logThreads = False
logging.logAsyncioTasks = False
logging.logMultiprocessing = False
logging.logProcesses = False

# Initialise root logger
logging.basicConfig(level=logging.CRITICAL,
    format="%(asctime)s [%(levelname)s] [%(name)s]: %(message)s",
    datefmt="%m-%d-%Y %H:%M:%S",
    handlers=[logging.StreamHandler(),
        logging.FileHandler(".logs/alsey.log", mode="a", encoding="utf-8")
    ])


# Globals
server_watchers = init_watchers()
discord_bot = None
notify_function = None


def main(args):
    log = logging.getLogger("MAIN")
    log.setLevel(logging.DEBUG)

    if args.discord == "off" and args.watcher == "off":
        print("All modules are disabled, exiting\n")
        raise SystemExit 

    # Exit if database fails initialisation
    if not db.initialise(): raise SystemExit

    # Run the discord bot
    if not args.discord or args.discord == "on":
        log.info("[Discord ON] - Discord bot operating")
        global discord_bot, notify_function
        try: discord_bot, notify_function = dc.init_bot(server_watchers)
        except FileNotFoundError:
            dc.log.critical("Discord token file not found")
            raise SystemExit
        else: threading.Thread(target=discord_bot.run, daemon=True).start()
    else: log.info("[Discord OFF] - Discord bot disabled")

    # Set websocket timeouts
    log.info(f"Set global socket timeout to {set_global_timeout(5)} secs")

    try: # Start the thread controller
        if not args.watcher or args.watcher == "prod":
            watcher_controller(log)
        elif args.watcher == "off":
            log.info("[Discord DEBUG mode] - Slay.one watcher disabled")
            while True: time.sleep(20)
        else: lobby_controller(log, args.watcher)
    except (KeyboardInterrupt, SystemExit):
        safe_shutdown()
    except Exception as err:
        log.critical(traceback.format_exc())
        safe_shutdown()


# Handles control of all regions [PROD]
def watcher_controller(log):
    log.info("[Watcher PROD mode] - Watching every lobby")
    gL_interval = 0
    while True:
        for watcher in server_watchers:
            # Check if watcher is connected
            if not watcher.connected:
                if watcher.thread:
                    watcher.thread.join()
                watcher.connect()
                continue
            
            # Run through blacklist notification queue
            while not blacklist_notifs.empty():
                ntf_info = blacklist_notifs.get()
                watcher.log.info(f"<{ntf_info[4]}> Targeted player ({ntf_info[1]}) joined")
                if discord_bot and notify_function: notify_function(ntf_info)
            
            # Look for any lobbies to terminate
            terminated = []
            for lobby in watcher.lobbies.values():
                if not lobby.has_joined() or not lobby.connected:
                    if lobby.term_timeout < 1:
                        lobby.disconnect("Failed joining lobby" if lobby.connected else None)
                        terminated.append(lobby.game_id)
                    else: lobby.term_timeout -= 1

            # Delete terminated lobbies
            for lobby_id in terminated:
                del watcher.lobbies[lobby_id]

            # Join lobbies in the game list
            if gL_interval == 0:
                for game in watcher.get_game_list():
                    if game["id"] not in watcher.lobbies:
                        watcher.join_lobby(game["id"])

            # Ping server
            if watcher.connected:
                watcher.send("ping")
            
            if (gL_interval := gL_interval+1) > 4:
                gL_interval = 0

        # Ping delay
        time.sleep(3)


# Control a single lobby [DEBUG]
def lobby_controller(log, lobby_addr):
    log.info(f"[Watcher DEBUG mode] - Watching a specific lobby: <{lobby_addr}>")
    try: # Error handling
        if len((lobby_addr := lobby_addr.split(":"))) != 2: raise ValueError()
        server_id, lobby_id = int(lobby_addr[0]), int(lobby_addr[1])
    except ValueError:
        log.error("Invalid lobby address")
        raise SystemExit(1)
    
    if server_id > len(server_watchers)-1:
        log.error(f"Server {server_id} does not exist")
        raise SystemExit(1)
    
    watcher = server_watchers[server_id]
    connected = False
    while True:
        if not connected:
            watcher.join_lobby(lobby_id)
            connected = True
        elif not watcher.lobbies[lobby_id].connected: break
        elif not watcher.lobbies[lobby_id].has_joined(): break
            
        time.sleep(5)
    raise SystemExit(0)


# Safely end all threads
def safe_shutdown():
    for watcher in server_watchers:
        watcher.disconnect("Shutdown")

        # Disconnect all lobbies
        for lobby in list(watcher.lobbies.values()):
            lobby.disconnect("Shutdown")
        watcher.lobbies = {}
    
    # Disconnect Discord bot
    if discord_bot: discord_bot.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-d", "--discord", help="Activate or deactivate the discord bot", choices=["on", "off"])
    parser.add_argument("-w", "--watcher", help="Watcher mode: [prod, off, {region_id}:{game_id}")
    main(parser.parse_args())

