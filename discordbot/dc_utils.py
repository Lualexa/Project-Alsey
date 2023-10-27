from discord import Embed
from discord.ui import View
from discord.ext.commands import Context


async def reply(ctx: Context, msg: str=None, *, embed: Embed=None, view: View=None):
    return await ctx.reply(msg, embed=embed, view=view, mention_author=False, ephemeral=True)