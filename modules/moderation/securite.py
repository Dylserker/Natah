import discord
from discord import app_commands
from discord.ext import commands

from utils.checks import staff, peut_moderer
from utils.outils import repondre
from utils.theme import ROUGE
from utils.verrous import verrouiller, deverrouiller


class Securite(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(description="Alerte rouge : sceller le serveur")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.default_permissions(administrator=True)
    async def raidmode(self, i: discord.Interaction, actif: bool):
        await i.response.defer(ephemeral=True)
        await self.bot.db.regler(i.guild_id, "raid", actif)
        faits = echecs = 0
        for salon in i.guild.text_channels:
            try:
                if actif:
                    faits += await verrouiller(self.bot, salon, "Raid")
                else:
                    faits += await deverrouiller(self.bot, salon)
            except discord.HTTPException:
                echecs += 1
        titre = "ALERTE ROUGE" if actif else "Fin d'alerte"
        texte = f"{faits} salon(s) modifié(s), {echecs} échec(s). Par {i.user.mention}"
        await self.bot.journal(i.guild, titre, texte, ROUGE)
        await repondre(i, texte)

    @app_commands.command(description="Bannir plusieurs identifiants (50 maximum)")
    @app_commands.checks.has_permissions(ban_members=True)
    @app_commands.default_permissions(ban_members=True)
    async def massban(self, i: discord.Interaction, liste_ids: str, raison: app_commands.Range[str, 1, 500] = "Raid"):
        await i.response.defer(ephemeral=True)
        morceaux = liste_ids.replace(",", " ").split()[:50]
        ids = {int(m) for m in morceaux if m.isdigit() and 17 <= len(m) <= 20}
        bannis = 0
        for identifiant in ids:
            cible = i.guild.get_member(identifiant) or discord.Object(identifiant)
            if not await peut_moderer(i, cible):
                continue
            try:
                await i.guild.ban(cible, reason=raison)
            except discord.HTTPException:
                continue
            await self.bot.db.executer(
                "DELETE FROM tempbans WHERE guild_id=%s AND user_id=%s", (i.guild_id, identifiant))
            await self.bot.db.ajouter(i.guild_id, identifiant, i.user.id, "ban", raison)
            bannis += 1
        await self.bot.journal(i.guild, "Bannissement massif", f"{bannis} compte(s) par {i.user.mention}", ROUGE)
        await repondre(i, f"{bannis}/{len(ids)} compte(s) banni(s).")

    @app_commands.command(description="Valider un membre à l'entrée")
    @staff("manage_roles")
    async def verify(self, i: discord.Interaction, membre: discord.Member):
        await i.response.defer(ephemeral=True)
        conf = await self.bot.db.config(i.guild_id)
        role = i.guild.get_role(conf["verifrole_id"] or 0)
        if not role:
            return await repondre(i, "Définis d'abord /config verifrole.")
        await membre.add_roles(role, reason=f"Vérifié par {i.user}")
        await self.bot.journal(i.guild, "Tenno vérifié", f"{membre.mention} par {i.user.mention}")
        await repondre(i, "Accès accordé.")

    @app_commands.command(description="Signaler un abus au staff")
    @app_commands.checks.cooldown(1, 60)
    async def report(self, i: discord.Interaction, membre: discord.User, raison: app_commands.Range[str, 5, 500]):
        await i.response.defer(ephemeral=True)
        conf = await self.bot.db.config(i.guild_id)
        if not i.guild.get_channel(conf["logs_id"] or 0):
            return await repondre(i, "Le salon du staff n'est pas configuré.")
        await self.bot.journal(i.guild, "Signalement",
                               f"Visé : {membre.mention}\nPar : {i.user.mention}\nSalon : {i.channel.mention}\n{raison}", ROUGE)
        await repondre(i, "Signalement transmis au Lotus.")


async def setup(bot):
    await bot.add_cog(Securite(bot))
