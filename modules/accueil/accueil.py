import discord
from discord.ext import commands

from utils.theme import carte, ROUGE


class Accueil(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, membre):
        serveur = membre.guild
        conf = await self.bot.db.config(serveur.id)
        if conf["raid"]:
            await membre.kick(reason="Alerte rouge : arrivées bloquées")
            return await self.bot.journal(serveur, "Arrivée bloquée", membre.mention, ROUGE)
        await self.bot.journal(serveur, "Arrivée", f"{membre.mention} (`{membre.id}`)")
        if role := serveur.get_role(conf["autorole_id"] or 0):
            try:
                await membre.add_roles(role)
            except discord.Forbidden:
                print("Autorole impossible : vérifie la position de mon rôle")
        if serveur.system_channel:
            await serveur.system_channel.send(embed=carte(
                "Un Tenno s'éveille", f"Bienvenue {membre.mention} ! Le Lotus veille sur toi."))

    @commands.Cog.listener()
    async def on_member_remove(self, membre):
        await self.bot.journal(membre.guild, "Départ", f"{membre.mention} (`{membre.id}`)")


async def setup(bot):
    await bot.add_cog(Accueil(bot))
