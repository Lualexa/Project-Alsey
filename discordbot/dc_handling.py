import asyncio, logging, traceback, math, socket

# Discord Imports
from discord.ext.commands import Bot, Context
from discord.ext.commands import errors as DiscordErrors
from discord.app_commands import CommandSyncFailure, TranslationError
from discord.ui import View, Button, Select
from discord import Interaction, Intents, Embed, SelectOption, ButtonStyle, HTTPException

from database import db_handling
from watchers import regions
from discordbot.dc_utils import reply

# Error related imports
from aiohttp import client_exceptions as aiohttp_errors


# Discord Logger
log = logging.getLogger("DISCORD")
log.setLevel(logging.DEBUG)

from time import perf_counter, monotonic
process_start = perf_counter()

user_API = "https://eu.slay.one:3000/user/"
ntf_record = {}

# Modes
modes = ("NULL", "Team Deathmatch", "Capture The Flag", "Infection", "Deathmatch", "Infection")

# Discord client Wrapper
class discordBot:
    def __init__(self) -> None:
        with open("discordbot/token.txt", "r") as token:
            self.token = token.read()
        
        intent = Intents.default()
        intent.message_content = True
        self.client = Bot(
            command_prefix = "!",
            help_command = None,
            intents = intent)
    
    def run(self): # Run client [BLOCKING]
        try: self.client.run(self.token, log_handler=None)
        except (socket.gaierror, aiohttp_errors.ClientConnectorError) as err:
            log.error(f"Failed to establish a connection with Discord")
        except Exception as err:
            log.error(f"Unexpected error caught: {err}\n"+traceback.format_exc())
        self.client = None

    def close(self): # Safely close client
        if not self.client: return
        asyncio.run_coroutine_threadsafe(self.client.close(), self.client.loop)


# Define event handlers and return new client
def init_bot(watchers):
    new_bot = discordBot()
    client = new_bot.client
    # Load notification channels
    with open("discordbot/channels.txt", "r") as file:
        notif_channels = [int(channel) for channel in file.read().strip().split()]

    # Handle discord events
    @client.event
    async def on_ready():
        global analysis_conn, blacklist_db
        blacklist_db = db_handling.NewBlacklistConnection()
        analysis_conn = db_handling.NewAnalysisConnection()

        log.info(f"{client.user.name} connected to discord")
    
    @client.event
    async def on_command_error(ctx: Context, err: Exception):
        if isinstance(err, DiscordErrors.CommandNotFound): return

        await reply(ctx, f"```diff\n-Command Error: {err}```")
        try: raise err
        except Exception:
            log.error("Command error: "+traceback.format_exc())



    # ================================================================================================
    #                                     General commands
    # ================================================================================================
    @client.command() # For syncing application commands in guilds
    async def tree_sync(ctx: Context):
        try: synced_cmds = await client.tree.sync()
        except (HTTPException, CommandSyncFailure, TranslationError) as err:
            await reply(ctx, f"```diff\n-Failed to sync application commands\n Error: {err}```")
            return log.error(f"Failed to sync commands: {err}")
            
        log.info((notif := f"Sucessfully synced {len(synced_cmds)} commands"))
        await reply(ctx, f"```diff\n+{notif}```")


    # Test the current latency with discord
    @client.hybrid_command(description="Test the current latency with discord")
    async def ping(ctx: Context):
        await reply(ctx, f"`Latency:  {int(client.latency*1000)}ms`")
    

    # Return Alsey's current uptime
    @client.hybrid_command(description="Show Alsey's current uptime")
    async def uptime(ctx: Context):
        def fmt_time(secs: int) -> str:
            def pad(x:int) -> str:
                return str(x).rjust(2)
            days, rem = divmod(secs, 86400)
            hours, rem = divmod(rem, 3600)
            mins, secs = divmod(rem, 60)
            return f"{pad(days)}d:{pad(hours)}h:{pad(mins)}m:{pad(secs)}s"
        await reply(ctx,
            f"`Server Uptime:  [{fmt_time(int(monotonic()))}]`\n"+
            f"`Process Uptime: [{fmt_time(int(perf_counter() - process_start))}]`")
    

    # Get lobby connection status
    @client.hybrid_command(description="Get lobby connection status")
    async def status(ctx: Context):
        message = ""
        for watcher in watchers:
            message += f"\n------------------------------------------\n[{watcher.region}] "
            if watcher.connected:
                message += "Watcher Connected\n"
            else: message += "Watcher Disconnected\n"
            
            # Get lobby info
            lobby_counter = 0
            for lobby in watcher.lobbies.values():
                if not lobby.connected: continue
                else: lobby_counter += 1

                message += f"    \____ <{lobby.game_id}>  "
                players, guests = (0,0)
                for player in lobby.players.values():
                    if player[0] > 0: players += 1
                    elif player[0] == -1: guests += 1
                else: message += f"players: {players}, guests: {guests}\n"

            # If lobby is empty
            if lobby_counter == 0: message += "    \____ `zzZ` // (no lobbies)\n"

        await reply(ctx, "```js\n"+message+"```")
    


    # ================================================================================================
    #                                Blacklist Management commands
    # ================================================================================================

    # Show current blacklist
    @client.hybrid_command(description="Show the global player blacklist")
    async def blacklist(ctx: Context):
        embed, view, info = generate_blacklist(ctx.author.id)
        msg = await reply(ctx, embed=embed, view=view)

        if ctx.author.id in embeds and embeds[ctx.author.id]["msg"]:
            await embeds[ctx.author.id]["msg"].delete()
        embeds[ctx.author.id] = {
            "msg": msg,
            "page": info["page"],
            "total": info["total"]
        }
    

    # Add a player to the blacklist
    @client.hybrid_command(description="Add a player to the blacklist")
    async def add(ctx: Context, player_id:int, name:str, reason:str=""):
        target_info = f"<{player_id}> {name} - {reason}"

        if (sucess := blacklist_db.add_target((player_id, name, reason))):
              msg = f"+ Sucessfully added target\n{target_info}"
        elif sucess == False:
              msg =  "- Target has already been added to the blacklist"
        else: msg =  "- An internal error occured in the database"

        await reply(ctx, f"```diff\n{msg}```")
    

    # Remove a player from the blacklist
    @client.hybrid_command(description="Remove a player from blacklist")
    async def remove(ctx: Context, player_id:str):
        targets_info = ""
        for pid in player_id.split(","):
            if not (target := blacklist_db.get_target(int(pid))):
                await reply(ctx, f"```diff\n-Player {pid} does not exist```")
                continue

            if blacklist_db.remove_target(pid):
                targets_info += f"<{pid}> {target['name']} - {target['reason']}\n"
            else: await reply(ctx, f"```diff\n- Failed to remove player {pid} due to to an internal error```")
        
        if targets_info:
            await reply(ctx, f"```diff\n+ Forgiven player(s):\n{targets_info}```")
        

    # Edit information about a blacklisted player
    @client.hybrid_command(description="edit the target's info from blacklist")
    async def edit(ctx: Context, player_id:int, name:str="", reason:str=""):
        if not name and not reason:
            await reply(ctx, "```diff\n- No data to update, pass a new name and or a reason```")
            return
        elif not (target := blacklist_db.get_target(player_id)):
            await reply(ctx, f"```diff\n- Player {player_id} not found in the blacklist```")
            return

        new_info = f"{name if name else target['name']} - {reason if reason else target['reason']}"
        if blacklist_db.edit_target(player_id, name, reason):
            await reply(ctx, f"```diff\n+Sucessfully updated target info\nNew entry: <{player_id}> {new_info}```")
        else: await reply(ctx, "```diff\n- Failed updating the target entry due to an internal error```")
    


    # ================================================================================================
    #                                Notification related functions
    # ================================================================================================
    def target_notify(info: tuple):
        # Function for sending a notification embed to a channel
        async def send(channel_id, embed):
            if not (channel := client.get_channel(channel_id)):
                channel = await client.fetch_channel(channel_id)
            await channel.send(embed=embed)

        # Return if notification has already been sent or save record
        global ntf_record
        if (pid := str(info[0])) in ntf_record and (
            info[3] == ntf_record[pid]["server"] and
            info[4] == ntf_record[pid]["game"]): return
        else: ntf_record[pid] = {
            "server":info[3],
            "game":  info[4]
        }

        if info[2]: # Format player name
            player_clan = f"[{info[2]}] "
        else: player_clan = ""

        # Build notification embed
        lobby_link = f"https://slay.one/?server={info[3]}&game={info[4]}"
        embed = Embed(title = f"{player_clan+info[1]} joined a lobby", url=user_API+pid,color = None)
        embed.add_field(name="Lobby Link", value=f"[[ GO HUNT ]]({lobby_link})\n`<{regions[info[3]]}:{info[4]}:{info[5]}>`")
        embed.add_field(name=f"Info", value=f"mode - `{modes[info[5]]}`\nplayer - `{pid}`\n")

        # Send out notifications to all registered channels
        for channel in notif_channels: client.loop.create_task(send(channel, embed))
    

    # Discord command for setting a channel's notification status
    @client.hybrid_command(description="Toggle channel notification status")
    async def notify(ctx: Context):
        for i, cid in enumerate(notif_channels):
            if cid == ctx.channel.id:
                del notif_channels[i]
                msg = f"+ Disabled blacklist notifications on this channel"
                break
        else:
            notif_channels.append(ctx.channel.id)
            msg = f"+ Enabled blacklist notifications on this channel"
        
        with open("discordbot/channels.txt", "w") as file:
            file.write(" ".join(map(str, notif_channels)))

        await reply(ctx, f"```diff\n{msg}```")
    
    @client.hybrid_command()
    async def search(ctx: Context, keyword: str):
        embed, view, info = generate_resultlist(ctx.author.id, keyword, 0)
        msg = await reply(ctx, embed=embed, view=view)

        if ctx.author.id in embeds and embeds[ctx.author.id]["msg"]:
            await embeds[ctx.author.id]["msg"].delete()
        embeds[ctx.author.id] = {
            "msg": msg,
            "page": info["page"],
            "total": info["total"],
            "keyword": info["keyword"]
        }
    
    @client.hybrid_command()
    async def search_recent(ctx: Context, keyword: str):
        embed, view, info = generate_resultlist(ctx.author.id, keyword, 1)
        msg = await reply(ctx, embed=embed, view=view)

        if ctx.author.id in embeds and embeds[ctx.author.id]["msg"]:
            await embeds[ctx.author.id]["msg"].delete()
        embeds[ctx.author.id] = {
            "msg": msg,
            "page": info["page"],
            "total": info["total"],
            "rkeyword": info["keyword"]
        }

    @client.hybrid_command()
    async def search_player(ctx: Context, playerid: int, keyword: str):
        embed, view, info = generate_resultlist(ctx.author.id, keyword, 2, playerid=playerid)
        msg = await reply(ctx, embed=embed, view=view)

        if ctx.author.id in embeds and embeds[ctx.author.id]["msg"]:
            await embeds[ctx.author.id]["msg"].delete()
        embeds[ctx.author.id] = {
            "msg": msg,
            "page": info["page"],
            "total": info["total"],
            "rkeyword": info["keyword"]
        }

    # Return new discord bot object
    return new_bot, target_notify




embeds = {}
THINGS_PER_EMBED = 5

def generate_blacklist(user_id: int, page:int=None):
    blacklist_targets = blacklist_db.dump_targets()
    total_pages = math.ceil(len(blacklist_targets)/THINGS_PER_EMBED)

    embed = Embed(
        title=f"Blacklist ({len(blacklist_targets)})",
        description="Here are all the targeted players",
        color=None)

    view = View(timeout=None)

    if (not page or page+1 > total_pages): page = 0
    
    for i in range(THINGS_PER_EMBED):
        num = i+(page*THINGS_PER_EMBED)
        if num >= len(blacklist_targets): break

        target = blacklist_targets[num]
        embed.add_field(name="", value=(
            f"**``{num}.`` [<{target['player_id']}>](https://eu.slay.one:3000/user/{target['player_id']}/)** "+
            f"{target['name']} - {target['reason'] if target['reason'] != '' else ''}"), inline=False)
    
    if total_pages == 0:
        embed.add_field(name="", value="No player is being targeted so far")
    embed.set_footer(text=f"Page {page+1 if total_pages != 0 else 0}/{total_pages}")

    view.add_item(PreviousPage(user_id, True if page == 0 else False))
    view.add_item(NextPage(user_id, True if page == total_pages-1 else False))
    view.add_item(RefreshPage(user_id))
    view.add_item(Pages(user_id, page, total_pages))

    return embed, view, {
        "page": page,
        "total": total_pages}

def generate_resultlist(user_id: int, keyword, mode:int, page:int=None, playerid:int=None):
    result = sorted(analysis_conn.searchBy(keyword) if mode == 0
                    else analysis_conn.searchRecentBy(keyword) if mode == 1
                    else analysis_conn.searchSpecificBy(playerid, keyword) if mode == 2 else [],
                    key=lambda data: data["message_sum"], reverse=True)

    total_pages = math.ceil(len(result)/THINGS_PER_EMBED)

    embed = Embed(
        title=f"Search Result",
        description=f"Here is the result that searched by `{keyword}`",
        color=None)

    view = View(timeout=None)

    if (not page or page+1 > total_pages): page = 0

    for i in range(THINGS_PER_EMBED):
        num = i+(page*THINGS_PER_EMBED)
        if num >= len(result): break
        data = result[num]
        if mode == 0 or mode == 2:
            embed.add_field(name="", value=(
                f"``{num}.`` **"+data["player_name"]+
                " (["+str(data["player_id"])+f"](https://eu.slay.one:3000/user/"+str(data["player_id"])+"))"
                f"** has said `{keyword}` "+
                str(data["message_sum"])+" times"), inline=False)
        elif mode == 1:
            embed.add_field(name="", value=(
                f"``{num}.`` **"+data["player_name"]+
                " (["+str(data["player_id"])+f"](https://eu.slay.one:3000/user/"+str(data["player_id"])+"))"
                f"** said `{keyword}` at "+
                "<t:"+str(data["timestamp"])+":F> lately"), inline=False)
            
    
    if total_pages == 0:
        embed.add_field(name="", value=f"Couldn't found anyone has said `{keyword}`")
    embed.set_footer(text=f"Page {page+1 if total_pages != 0 else 0}/{total_pages}")

    view.add_item(PreviousPage(user_id, True if page == 0 else False))
    view.add_item(NextPage(user_id, True if page == total_pages-1 else False))
    view.add_item(RefreshPage(user_id))
    view.add_item(Pages(user_id, page, total_pages))

    return embed, view, {
        "page": page,
        "total": total_pages,
        "keyword": keyword}

# ==================================================================================================
#                                 Discord Interactions handling
# ==================================================================================================
class RefreshPage(Button):
    def __init__(self, id):
        super().__init__(
            custom_id = str(id)+"r",
            style = ButtonStyle.blurple,
            emoji = "\U0001F504",
            row = 0
        )
    
    async def callback(self, itr: Interaction):
        id = int(self.custom_id.replace("r", ""))
        if itr.user.id != id:
            await itr.response.send_message(("```diff\n-Permission Denied``````"
                                             +"Reason: You aren't the owner of this UI```"),ephemeral=True)
            return
        ui = embeds[id]

        if "keyword" in ui: embed, view, info = generate_resultlist(id, ui["keyword"], 0)
        elif "rkeyword" in ui: embed, view, info = generate_resultlist(id, ui["rkeyword"], 1)
        else: embed, view, info = generate_blacklist(id)

        try: await ui["msg"].edit(embed=embed, view=view)
        except: pass
        else: await itr.response.defer()

        embeds[id] = {
            "msg": ui["msg"],
            "page": info["page"],
            "total": info["total"]
        }
        if "keyword" in ui: embeds[id].update({"keyword": info["keyword"]})
        elif "rkeyword" in ui: embeds[id].update({"rkeyword": info["keyword"]})

class NextPage(Button):
    def __init__(self, id, disabled):
        super().__init__(
            custom_id = str(id)+"n",
            style = ButtonStyle.blurple,
            emoji = "\U000025B6",
            disabled = disabled,
            row = 0
        )

    async def callback(self, itr: Interaction):
        id = int(self.custom_id.replace("n", ""))
        if itr.user.id != id:
            await itr.response.send_message(("```diff\n-Permission Denied``````"
                                             +"Reason: You aren't the owner of this UI```"),ephemeral=True)
            return
        ui = embeds[id]

        if ui["page"]+1 != ui["total"]:
            ui["page"] += 1

        if "keyword" in ui: embed, view, info = generate_resultlist(id, ui["keyword"], 0, ui["page"])
        elif "rkeyword" in ui: embed, view, info = generate_resultlist(id, ui["rkeyword"], 1, ui["page"])
        else: embed, view, info = generate_blacklist(id, ui["page"])

        try: await ui["msg"].edit(embed=embed, view=view)
        except: pass
        else: await itr.response.defer()

        embeds[id] = {
            "msg": ui["msg"],
            "page": info["page"],
            "total": info["total"]
        }
        if "keyword" in ui: embeds[id].update({"keyword": info["keyword"]})
        elif "rkeyword" in ui: embeds[id].update({"rkeyword": info["keyword"]})

class PreviousPage(Button):
    def __init__(self, id: int, disabled):
        super().__init__(
            custom_id = str(id)+"p",
            style = ButtonStyle.blurple,
            emoji = "\U000025C0",
            disabled = disabled,
            row = 0
        )
    async def callback(self, itr: Interaction):
        id = int(self.custom_id.replace("p", ""))
        if itr.user.id != id:
            await itr.response.send_message(("```diff\n-Permission Denied``````"
                                             +"Reason: You aren't the owner of this UI```"),ephemeral=True)
            return
        ui = embeds[id]

        if ui["page"] != 0:
            ui["page"] -= 1

        if "keyword" in ui: embed, view, info = generate_resultlist(id, ui["keyword"], 0, ui["page"])
        elif "rkeyword" in ui: embed, view, info = generate_resultlist(id, ui["rkeyword"], 1, ui["page"])
        else: embed, view, info = generate_blacklist(id, ui["page"])

        try: await ui["msg"].edit(embed=embed, view=view)
        except: pass
        else: await itr.response.defer()

        embeds[id] = {
            "msg": ui["msg"],
            "page": info["page"],
            "total": info["total"]
        }
        if "keyword" in ui: embeds[id].update({"keyword": info["keyword"]})
        elif "rkeyword" in ui: embeds[id].update({"rkeyword": info["keyword"]})

def get_page_options(page: int, total: int, surround: int):
    options = []
    options.append(SelectOption(
        label="1",
        value=str(0),
        emoji= "\U0001F4CD" if 1 == page else None
    ))
    
    for p in range(page - surround, page + surround + 1):
        if 1 <= p <= total:
            options.append(SelectOption(
                label=str(p),
                value=str(p-1),
                emoji= "\U0001F4CD" if p == page else None
            ))

    aset = set()
    def __pro(opt: SelectOption) -> SelectOption:
        aset.add(opt.value)
        return opt

    if total != 1 and total != 0:
        options.append(SelectOption(
            label=str(total),
            value=str(total-1),
            emoji= "\U0001F4CD" if total == page else None
        ))

    return [__pro(opt) for opt in options if opt.value not in aset]

class Pages(Select):
    def __init__(self, id, page, total):
        opts = get_page_options(page+1, total, 3)
        super().__init__(
            custom_id = str(id)+"s",
            options = opts,
            placeholder = "Pages Select Option",
            disabled = True if total == 1  or total == 0 else False,
            row = 1
        )
    
    async def callback(self, itr: Interaction):
        id = int(self.custom_id.replace("s", ""))
        if itr.user.id != id:
            await itr.response.send_message(("```diff\n-Permission Denied``````"
                                             +"Reason: You aren't the owner of this UI```"),ephemeral=True)
            return
        ui = embeds[id]

        ui["page"] = int(self.values[0])

        if "keyword" in ui: embed, view, info = generate_resultlist(id, ui["keyword"], 0, ui["page"])
        elif "rkeyword" in ui: embed, view, info = generate_resultlist(id, ui["rkeyword"], 1, ui["page"])
        else: embed, view, info = generate_blacklist(id, ui["page"])

        try: await ui["msg"].edit(embed=embed, view=view)
        except: pass
        else: await itr.response.defer()

        embeds[id] = {
            "msg": ui["msg"],
            "page": info["page"],
            "total": info["total"]
        }
        if "keyword" in ui: embeds[id].update({"keyword": info["keyword"]})
        elif "rkeyword" in ui: embeds[id].update({"rkeyword": info["keyword"]})
