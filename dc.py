import discord, threading, asyncio, logging
from time import perf_counter
from discord.ext.commands import Bot, Context, HelpCommand

# Discord Logger
log = logging.getLogger("DISCORD")
log.setLevel(logging.DEBUG)

# Discord client Wrapper
class discordBot:
    def __init__(self) -> None:
        with open("bot_token.txt", "r") as token:
            self.token = token.read()
        
        intent = discord.Intents.default()
        intent.message_content = True

        self.client = Bot(
            command_prefix = "!",
            help_command = None,
            intents = intent)
    
    ## I have no idea what this is for plz explain it flash
    # async def start(self):
    #     def __client_loop():
    #         async def __io_run(): await self.client.start(self.token)
    #         asyncio.run(__io_run())
    #     threading.Thread(target=__client_loop, daemon=True).start()
    
    def run(self):
        threading.Thread(target=self.client.run, args=[self.token], kwargs={"log_handler":None}, daemon=True).start()


    def close(self):
        asyncio.run_coroutine_threadsafe(self.client.close(), self.client.loop)


# ==========================================================
#       Define event handlers and return new client
# ==========================================================
def init_bot(watchers):

    new_bot = discordBot()
    client = new_bot.client
    
    @client.event
    async def on_ready():
        log.info(f"{client.user.name} connected to discord")

    @client.command() # PING
    async def ping(ctx: Context):
        await ctx.reply(f"`Latency:  {int(client.latency*1000)}ms`", mention_author=False)
    
    @client.command() # UPTIME
    async def uptime(ctx: Context):
        days, rem = divmod(int(perf_counter()), 86400)
        hours, rem = divmod(rem, 3600)
        mins, secs = divmod(rem, 60)
        await ctx.reply(f"`Uptime:  {days}d:{hours}h:{mins}m:{secs}s`", mention_author=False)
    
    @client.command() # STATUS
    async def status(ctx: Context):
        message = ""
        for watcher in watchers:
            message += f"\n------------------------------------------\n[{watcher.region}] "
            if watcher.connected:
                message += "Connected\n"
            else: message += "Disconnected\n"

            lobby_counter = 0
            for lobby in watcher.lobbies.values():
                if not lobby.connected: continue

                lobby_counter += 1
                message += f"    \____ <{lobby.game_id}>  "

                players, guests = (0,0)
                for player in lobby.players.values():
                    if player[0] > 0: players += 1
                    elif player[0] == -1: guests += 1
                else: message += f"players: {players}, guests: {guests}\n"
            
            if lobby_counter == 0:
                message += "    \____ `zzZ` // (no lobbies)\n"

        await ctx.reply("```js\n"+message+"```", mention_author=False)

    return new_bot