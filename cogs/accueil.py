from discord.ext import commands


class Accueil(commands.Cog):
    @commands.Cog.listener()
    async def on_member_join(self, membre):
        salon = membre.guild.system_channel
        if salon:
            await salon.send(f"Bienvenue {membre.mention} !")


async def setup(bot):
    await bot.add_cog(Accueil())