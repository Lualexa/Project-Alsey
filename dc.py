import asyncio
import discord
import threading

from discord.ext.commands import Bot, Context, HelpCommand
from dataclasses import dataclass

def init_dc(token: str):
    dc = discordBot(token, InitData("!"))
    client = dc.client
    
    @client.event
    async def on_ready():
        print(f"{client.user.name} is online.")

    @client.command()
    async def ping(ctx: Context):
        await ctx.reply(f"{int(client.latency*1000)} ms", mention_author=False)

    return dc

@dataclass
class InitData:
    cmd_pre: str
    help_cmd: HelpCommand = None
    intents: discord.Intents = discord.Intents.all()


class discordBot:
    def __init__(self, token: str, i: InitData) -> None:
        self.token = token

        self.client = Bot(
            command_prefix = i.cmd_pre,
            help_command = i.help_cmd,
            intents = i.intents)
        
    # with no logger
    async def start(self):
        def __client_loop():
            async def __io_run():
                await self.client.start(self.token)
            
            asyncio.run(__io_run())
        
        threading.Thread(target=__client_loop).start()
    
    # with logger
    def run(self):
        def __client_loop():
            self.client.run(self.token)

        threading.Thread(target=__client_loop).start()

    def close(self):
        try: asyncio.run(self.client.close())
        except: pass