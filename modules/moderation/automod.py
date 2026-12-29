import re
import time
from collections import defaultdict, deque

import discord
from discord.ext import commands

from utils.checks import est_staff


class Automod(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.recents = defaultdict(lambda: deque(maxlen=6))

    async def filtrer(self, m, compter):
        if not m.guild or m.author.bot or not isinstance(m.author, discord.Member):
            return
        conf = await self.bot.db.config(m.guild.id)
        if not conf["automod"] or await est_staff(self.bot, m.author, "manage_messages"):
            return
        texte = m.content.lower()
        motif = None
        if any(re.search(rf"(?<!\w){re.escape(mot)}(?!\w)", texte)
               for mot in (conf["mots"] or "").split("\n") if mot):
            motif = "mot interdit"
        elif conf["liens"] and re.search(r"https?://|discord\.gg/", texte):
            motif = "lien interdit"
        elif len(m.raw_mentions) + len(m.raw_role_mentions) > conf["max_mentions"]:
            motif = "trop de mentions"
        elif compter and conf["antispam"]:
            file = self.recents[(m.guild.id, m.author.id)]
            file.append(time.monotonic())
            if len(file) == 6 and file[-1] - file[0] < 6:
                motif = "spam"
        if motif:
            try:
                await m.delete()
                await m.channel.send(f"{m.author.mention}, message bloqué : {motif}.", delete_after=5)
            except discord.HTTPException:
                return
            await self.bot.journal(m.guild, "Automod", f"{m.author.mention} : {motif}")

    @commands.Cog.listener()
    async def on_message(self, message):
        await self.filtrer(message, True)

    @commands.Cog.listener()
    async def on_message_edit(self, avant, apres):
        if avant.content != apres.content:
            await self.filtrer(apres, False)


async def setup(bot):
    await bot.add_cog(Automod(bot))
