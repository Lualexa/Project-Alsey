import database, threading, asyncio, logging, traceback, math
from time import perf_counter
from discord.ext.commands import Bot, Context
from discord.ui import View, Button, Select
from discord import Interaction, Intents, Embed, SelectOption, ButtonStyle

# Discord Logger
log = logging.getLogger("DISCORD")
log.setLevel(logging.DEBUG)
process_start = perf_counter()

# Database conn
db = None

# Discord client Wrapper
class discordBot:
    def __init__(self) -> None:
        with open("bot_token.txt", "r") as token:
            self.token = token.read()
        
        intent = Intents.default()
        intent.message_content = True
        self.client = Bot(
            command_prefix = "!",
            help_command = None,
            intents = intent)
    
    def run(self): # Run client
        threading.Thread(target=self.client.run, args=[self.token], kwargs={"log_handler":None}, daemon=True).start()

    def close(self): # Safely close client
        asyncio.run_coroutine_threadsafe(self.client.close(), self.client.loop)


# Define event handlers and return new client
def init_bot(watchers):
    new_bot = discordBot()
    client = new_bot.client
    
    # Event Handling
    @client.event
    async def on_ready():
        global db
        db = database.DiscordDBConnection()
        log.info(f"{client.user.name} connected to discord")
    
    @client.event
    async def on_command_error(ctx: Context, err: Exception):
        await ctx.reply(f"```diff\n-Command Error: {err}```", mention_author=False, ephemeral=True)
        try: raise err
        except Exception:
            log.error("Command error: "+traceback.format_exc())


    # ----------------------------------------------------------
    #                        Commands
    # ----------------------------------------------------------
    @client.command() # For syncing application commands in guilds
    async def tree_sync(ctx: Context):
        try: synced_cmds = await client.tree.sync()
        except (HTTPException, CommandSyncFailure, TranslationError) as err:
            await ctx.reply(("```diff\n-Failed to sync application commands\n Error: {err}```"), mention_author=False)
            return log.error(f"Failed to sync commands: {err}")
            
        log.info((notif := f"Sucessfully synced {len(synced_cmds)} commands"))
        await ctx.reply((f"```diff\n+{notif}```"), mention_author=False, ephemeral=True)


    # Test the current latency with discord
    @client.hybrid_command(description="Test the current latency with discord")
    async def ping(ctx: Context):
        await ctx.reply(f"`Latency:  {int(client.latency*1000)}ms`", mention_author=False, ephemeral=True)
    

    # Return Alsey's current uptime
    @client.hybrid_command(description="Show Alsey's current uptime")
    async def uptime(ctx: Context):
        days, rem = divmod(int(perf_counter()-start), 86400)
        hours, rem = divmod(rem, 3600)
        mins, secs = divmod(rem, 60)
        await ctx.reply(f"`Uptime:  {days}d:{hours}h:{mins}m:{secs}s`", mention_author=False, ephemeral=True)
    

    # Get lobby connection status
    @client.hybrid_command(description="Get lobby connection status")
    async def status(ctx: Context):
        message = ""
        for watcher in watchers:
            message += f"\n------------------------------------------\n[{watcher.region}] "
            if watcher.connected:
                message += "Connected\n"
            else: message += "Disconnected\n"
            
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

        await ctx.reply("```js\n"+message+"```", mention_author=False, ephemeral=True)
    

    # Show current blacklist
    @client.hybrid_command(description="Show the global player blacklist")
    async def blacklist(ctx: Context):
        embed, view, info = generate_blacklist(ctx.author.id)
        msg = await ctx.reply(embed=embed, view=view, mention_author=False, ephemeral=True)

        if ctx.author.id in embeds: await embeds[ctx.author.id]["msg"].delete()
        embeds[ctx.author.id] = {
            "msg": msg,
            "page": info["page"],
            "total": info["total"]
        }
    

    # Add a player to the blacklist
    @client.hybrid_command(description="Add a player to the blacklist")
    async def add(ctx: Context, player_id:int, name:str, reason:str=""):
        target_info = (
            f"Player_id:       {player_id}\n"+
            f"Name:            {name}\n"+
            f"Targeted_Reason: {reason}")

        if (sucess := db.add_target((player_id, name, reason))):
              msg = f"+Sucessfully added target\n{target_info}"
        elif sucess == False:
              msg =  "-Target has already been added to the blacklist"
        else: msg =  "-An internal error occured in the database"

        await ctx.reply((f"```diff\n{msg}```"), mention_author=False, ephemeral=True)
    

    # Remove a player from the blacklist
    @client.hybrid_command(description="Remove a player from blacklist")
    async def remove(ctx: Context, player_id:str):
        # This is fine for testing but in production we should probably not allow this
        if player_id == "all":
            db.remove_target(all=True)
            await ctx.reply("```diff\n+Sucess to remove all targets```", mention_author=False, ephemeral=True)
            return

        ids = player_id.split(",")
        targets_info = ""

        for pid in ids:
            target = db.get_target(int(pid))

            if not target:
                await ctx.reply(("```diff\n-Failed to remove target``````"
                                +f"PLayer ID: {pid}"
                                +f"``````Reason: This player isn't exist in blacklist, cannot be removed.```"), mention_author=False, ephemeral=True)
                continue

            tname = target["known_name"]
            treason = target["reason"]
            target_info = (f"Player_id:       {pid}\n"+
                           f"Name:            {tname}\n"+
                           f"Targeted_Reason: {treason}")

            sucess, err = db.remove_target(pid)

            if sucess:
                targets_info += "```"+target_info+"```"
            else:
                await ctx.reply(("```diff\n-Failed to remove target``````"
                                +target_info
                                +f"``````Reason: {err}```"), mention_author=False, ephemeral=True)
        
        if targets_info:
            await ctx.reply(("```diff\n+Sucess to remove targets```"
                            +targets_info), mention_author=False, ephemeral=True)
        

    
    @client.hybrid_command(description="edit the target's info from blacklist")
    async def edit(ctx: Context, player_id:int, info:str):
        global db
        target = db.get_target(player_id)
        info = info.split(",")
        name = info[0]
        reason = info[1]

        if not target:
            await ctx.reply(("```diff\n-Failed to edit target's info``````"
                            +f"PLayer ID: {player_id}"
                            +f"``````Reason: This player isn't exist in blacklist, cannot be edited.```"), mention_author=False, ephemeral=True)
            return

        tname = target["known_name"]
        treason = target["reason"]
        
        name = tname if name == "" else name
        reason = treason if reason == "" else "" if reason == "none" else reason

        sucess, err = db.edit_target(player_id, (name, reason))
        if sucess:
            target_info = (f"Player_id:       {player_id}\n"+
                           f"Name:            {name}\n"+
                           f"Targeted_Reason: {reason}")
            await ctx.reply(("```diff\n+Sucess to edit target's info``````"
                            +target_info+"```"), mention_author=False, ephemeral=True)
        else:
            target_info = (f"Player_id:       {player_id}\n"+
                           f"Name:            {tname}\n"+
                           f"Targeted_Reason: {treason}")
            await ctx.reply(("```diff\n-Failed to edit target's info``````"
                            +target_info
                            +f"``````Reason: {err}```"), mention_author=False, ephemeral=True)

    return new_bot

embeds = {}
TARGETS_PER_EMBED = 5

def generate_blacklist(user_id: int, page:int=None):
    global db
    blacklist = db.get_target(all=True)
    targets_sum = blacklist.__len__()
    total_pages = math.ceil(targets_sum/TARGETS_PER_EMBED)

    embed = Embed(
        title=f"Blacklist ({targets_sum})",
        description="Here are all the targeted players",
        color=None)

    view = View()
    view.timeout = None

    if (
        not page
        or page+1 > total_pages
    ):
        page = 0
    
    for i in range(TARGETS_PER_EMBED):
        num = i+(page*TARGETS_PER_EMBED)
        if num >= targets_sum:
            break

        target = blacklist[num]
        id = target["player_id"]
        name = target["known_name"]
        reason = target["reason"]

        embed.add_field(name=f"",
                        value=(f"**``{num}.`` [{id}](https://eu.slay.one:3000/user/{id}/)**\n"+
                                f"Target's name is ``{name}``. "+(
                                f"Reason for being targeted is {reason}. " if reason != "" else "")), inline=False)
    
    if total_pages == 0:
        embed.add_field(name="", value="No player is being targeted so far")
    
    embed.set_footer(text=f"Page {page+1 if total_pages != 0 else 0}/{total_pages}")

    view.add_item(PreviousPage(user_id, True if page == 0 else False))
    view.add_item(NextPage(user_id, True if page == total_pages-1 else False))
    view.add_item(RefreshPage(user_id))
    view.add_item(Pages(user_id, page, total_pages))

    return embed, view, {
        "page": page,
        "total": total_pages
    }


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

        embed, view, info = generate_blacklist(id)

        try: await ui["msg"].edit(embed=embed, view=view)
        except: pass
        else: await itr.response.defer()

        embeds[id] = {
            "msg": ui["msg"],
            "page": info["page"],
            "total": info["total"]
        }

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

        embed, view, info = generate_blacklist(id, ui["page"])

        try: await ui["msg"].edit(embed=embed, view=view)
        except: pass
        else: await itr.response.defer()

        embeds[id] = {
            "msg": ui["msg"],
            "page": info["page"],
            "total": info["total"]
        }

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

        embed, view, info = generate_blacklist(id, ui["page"])

        try: await ui["msg"].edit(embed=embed, view=view)
        except: pass
        else: await itr.response.defer()

        embeds[id] = {
            "msg": ui["msg"],
            "page": info["page"],
            "total": info["total"]
        }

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

        embed, view, info = generate_blacklist(id, ui["page"])

        try: await ui["msg"].edit(embed=embed, view=view)
        except: pass
        else: await itr.response.defer()

        embeds[id] = {
            "msg": ui["msg"],
            "page": info["page"],
            "total": info["total"]
        }