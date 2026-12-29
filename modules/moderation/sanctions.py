import time
from datetime import timedelta
from typing import Union

import discord
from discord import app_commands
from discord.ext import commands, tasks

from utils.checks import staff, peut_moderer
from utils.outils import duree, repondre
from utils.theme import carte, ROUGE

Raison = app_commands.Range[str, 1, 500]
Cible = Union[discord.Member, discord.User]


class Sanctions(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        self.debannir.start()

    async def cog_unload(self):
        self.debannir.cancel()

    async def noter(self, i, cible, action, raison):
        numero = await self.bot.db.ajouter(i.guild_id, cible.id, i.user.id, action, raison)
        texte = f"{cible.mention} (`{cible.id}`)\nPar {i.user.mention}\nMotif : {raison}"
        await self.bot.journal(i.guild, f"{action.capitalize()} · dossier #{numero}", texte, ROUGE)
        await repondre(i, embed=carte(f"{action.capitalize()} · #{numero}", texte, ROUGE))

    async def oublier_tempban(self, guild_id, user_id):
        await self.bot.db.executer(
            "DELETE FROM tempbans WHERE guild_id=%s AND user_id=%s", (guild_id, user_id))

    @app_commands.command(description="Avertir un Tenno")
    @staff("moderate_members")
    async def warn(self, i: discord.Interaction, membre: discord.Member, raison: Raison, prevenir: bool = True):
        await i.response.defer(ephemeral=True)
        if not await peut_moderer(i, membre):
            return
        if prevenir:
            try:
                await membre.send(embed=carte(f"Avertissement · {i.guild.name}", raison, ROUGE))
            except discord.HTTPException:
                await repondre(i, "MP impossible (messages privés fermés).")
        await self.noter(i, membre, "avertissement", raison)

    @app_commands.command(description="Retirer un avertissement précis")
    @staff("moderate_members")
    async def unwarn(self, i: discord.Interaction, membre: discord.User, id_warn: int):
        await i.response.defer(ephemeral=True)
        if membre.id == i.user.id:
            return await repondre(i, "Tu ne peux pas modifier ton propre dossier.")
        _, nombre, _ = await self.bot.db.executer(
            "DELETE FROM sanctions WHERE id=%s AND guild_id=%s AND user_id=%s AND action='avertissement'",
            (id_warn, i.guild_id, membre.id))
        if nombre:
            await self.bot.journal(i.guild, "Avertissement retiré", f"#{id_warn} de {membre.mention} par {i.user.mention}")
        await repondre(i, "Avertissement retiré." if nombre else "Avertissement introuvable.")

    @app_commands.command(description="Effacer tous les avertissements d'un membre")
    @staff("administrator")
    async def clearwarns(self, i: discord.Interaction, membre: discord.User):
        await i.response.defer(ephemeral=True)
        if membre.id == i.user.id:
            return await repondre(i, "Tu ne peux pas modifier ton propre dossier.")
        _, nombre, _ = await self.bot.db.executer(
            "DELETE FROM sanctions WHERE guild_id=%s AND user_id=%s AND action='avertissement'",
            (i.guild_id, membre.id))
        await self.bot.journal(i.guild, "Dossier purgé", f"{nombre} avertissement(s) de {membre.mention} par {i.user.mention}")
        await repondre(i, f"{nombre} avertissement(s) effacé(s).")

    @app_commands.command(description="Exclure temporairement (ex : 60s, 10m, 2h, 7j)")
    @staff("moderate_members")
    async def timeout(self, i: discord.Interaction, membre: discord.Member, temps: str, raison: Raison = "Aucune"):
        await i.response.defer(ephemeral=True)
        delai = duree(temps)
        if not delai or not timedelta(seconds=60) <= delai <= timedelta(days=28):
            return await repondre(i, "Durée entre 60s et 28j.")
        if await peut_moderer(i, membre):
            await membre.timeout(delai, reason=raison)
            await self.noter(i, membre, "timeout", f"{raison} ({temps})")

    @app_commands.command(description="Lever l'exclusion temporaire")
    @staff("moderate_members")
    async def untimeout(self, i: discord.Interaction, membre: discord.Member, raison: Raison = "Aucune"):
        await i.response.defer(ephemeral=True)
        if await peut_moderer(i, membre):
            await membre.timeout(None, reason=raison)
            await self.noter(i, membre, "untimeout", raison)

    @app_commands.command(description="Expulser du relais")
    @staff("kick_members")
    async def kick(self, i: discord.Interaction, membre: discord.Member, raison: Raison = "Aucune"):
        await i.response.defer(ephemeral=True)
        if await peut_moderer(i, membre):
            await membre.kick(reason=raison)
            await self.noter(i, membre, "kick", raison)

    @app_commands.command(description="Bannir définitivement")
    @staff("ban_members")
    async def ban(self, i: discord.Interaction, membre: Cible, raison: Raison = "Aucune",
                  suppr_jours: app_commands.Range[int, 0, 7] = 0):
        await i.response.defer(ephemeral=True)
        if await peut_moderer(i, membre):
            await i.guild.ban(membre, reason=raison, delete_message_seconds=suppr_jours * 86400)
            await self.oublier_tempban(i.guild_id, membre.id)
            await self.noter(i, membre, "ban", raison)

    @app_commands.command(description="Bannir pour une durée (ex : 12h, 7j)")
    @staff("ban_members")
    async def tempban(self, i: discord.Interaction, membre: Cible, temps: str, raison: Raison = "Aucune"):
        await i.response.defer(ephemeral=True)
        delai = duree(temps)
        if not delai or not timedelta(seconds=60) <= delai <= timedelta(days=365):
            return await repondre(i, "Durée entre 60s et 365j.")
        if await peut_moderer(i, membre):
            await i.guild.ban(membre, reason=raison, delete_message_seconds=0)
            await self.bot.db.executer(
                "REPLACE INTO tempbans (guild_id, user_id, fin) VALUES (%s, %s, %s)",
                (i.guild_id, membre.id, int(time.time() + delai.total_seconds())))
            await self.noter(i, membre, "tempban", f"{raison} ({temps})")

    @app_commands.command(description="Bannir puis débannir pour purger les messages")
    @staff("ban_members")
    async def softban(self, i: discord.Interaction, membre: discord.Member, raison: Raison = "Aucune"):
        await i.response.defer(ephemeral=True)
        if await peut_moderer(i, membre):
            await i.guild.ban(membre, reason=raison, delete_message_seconds=7 * 86400)
            await i.guild.unban(membre, reason="Softban")
            await self.noter(i, membre, "softban", raison)

    @app_commands.command(description="Débannir avec l'identifiant Discord")
    @staff("ban_members")
    async def unban(self, i: discord.Interaction, id_utilisateur: str, raison: Raison = "Aucune"):
        await i.response.defer(ephemeral=True)
        try:
            utilisateur = await self.bot.fetch_user(int(id_utilisateur))
            await i.guild.unban(utilisateur, reason=raison)
        except (ValueError, discord.NotFound):
            return await repondre(i, "Identifiant invalide ou compte non banni.")
        await self.oublier_tempban(i.guild_id, utilisateur.id)
        await self.noter(i, utilisateur, "unban", raison)

    @tasks.loop(seconds=60)
    async def debannir(self):
        try:
            lignes = await self.bot.db.lire("SELECT * FROM tempbans WHERE fin<=%s", (int(time.time()),))
            for ligne in lignes:
                serveur = self.bot.get_guild(ligne["guild_id"])
                if not serveur:
                    continue
                try:
                    await serveur.unban(discord.Object(ligne["user_id"]), reason="Fin du tempban")
                except discord.NotFound:
                    pass
                except discord.HTTPException:
                    continue
                await self.oublier_tempban(serveur.id, ligne["user_id"])
                await self.bot.journal(serveur, "Fin de bannissement", f"<@{ligne['user_id']}> peut revenir.")
        except Exception as erreur:
            print("Erreur tempban :", erreur)

    @debannir.before_loop
    async def attendre(self):
        await self.bot.wait_until_ready()


async def setup(bot):
    await bot.add_cog(Sanctions(bot))
