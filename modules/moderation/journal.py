from discord.ext import commands


class Journal(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message_delete(self, m):
        if m.guild and not m.author.bot:
            await self.bot.journal(m.guild, "Message supprimé",
                                   f"{m.author.mention} dans {m.channel.mention}\n{m.content[:1500]}")

    @commands.Cog.listener()
    async def on_message_edit(self, avant, apres):
        if avant.guild and not avant.author.bot and avant.content != apres.content:
            await self.bot.journal(avant.guild, "Message modifié",
                                   f"{avant.author.mention} dans {avant.channel.mention}\n"
                                   f"Avant : {avant.content[:1500]}\nAprès : {apres.content[:1500]}")


async def setup(bot):
    await bot.add_cog(Journal(bot))
