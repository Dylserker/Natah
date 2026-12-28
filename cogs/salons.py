from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands

from utils.checks import staff
from utils.outils import duree, repondre
from utils.verrous import verrouiller, deverrouiller


class Confirmation(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=30)
        self.ok = False

    @discord.ui.button(label="Confirmer la destruction", style=discord.ButtonStyle.danger)
    async def confirmer(self, i: discord.Interaction, bouton: discord.ui.Button):
        self.ok = True
        await i.response.defer()
        self.stop()


class Salons(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(description="Purger des messages (moins de 14 jours)")
    @staff("manage_messages")
    async def clear(self, i: discord.Interaction, nombre: app_commands.Range[int, 1, 100],
                    membre: discord.User = None):
        await i.response.defer(ephemeral=True)
        restants = nombre

        def choisir(message):
            nonlocal restants
            if restants and (membre is None or message.author.id == membre.id):
                restants -= 1
                return True
            return False

        limite = nombre if membre is None else 500
        effaces = await i.channel.purge(
            limit=limite, check=choisir, oldest_first=False,
            after=discord.utils.utcnow() - timedelta(days=14))
        await self.bot.journal(i.guild, "Purge", f"{len(effaces)} message(s) dans {i.channel.mention} par {i.user.mention}")
        await repondre(i, f"{len(effaces)} message(s) purgé(s).")

    @app_commands.command(description="Mode lent (ex : 10s, 2m, ou 0s pour couper)")
    @staff("manage_channels")
    async def slowmode(self, i: discord.Interaction, temps: str, salon: discord.TextChannel = None):
        await i.response.defer(ephemeral=True)
        delai = duree(temps)
        if delai is None or delai.total_seconds() > 21600:
            return await repondre(i, "Durée entre 0s et 6h.")
        salon = salon or i.channel
        await salon.edit(slowmode_delay=int(delai.total_seconds()))
        await repondre(i, f"Mode lent de {salon.mention} : {temps}.")

    @app_commands.command(description="Sceller un salon")
    @staff("manage_channels")
    async def lock(self, i: discord.Interaction, salon: discord.TextChannel = None,
                   raison: app_commands.Range[str, 1, 500] = "Aucune"):
        await i.response.defer(ephemeral=True)
        salon = salon or i.channel
        fait = await verrouiller(self.bot, salon, raison)
        if fait:
            await self.bot.journal(i.guild, "Salon scellé", f"{salon.mention} par {i.user.mention}\n{raison}")
        await repondre(i, "Salon scellé." if fait else "Ce salon est déjà fermé ou privé.")

    @app_commands.command(description="Rouvrir un salon scellé")
    @staff("manage_channels")
    async def unlock(self, i: discord.Interaction, salon: discord.TextChannel = None):
        await i.response.defer(ephemeral=True)
        salon = salon or i.channel
        fait = await deverrouiller(self.bot, salon)
        await repondre(i, "Salon rouvert." if fait else "Ce salon n'a pas été scellé par moi.")

    @app_commands.command(description="Recréer un salon à zéro (irréversible)")
    @app_commands.checks.has_permissions(manage_channels=True)
    @app_commands.default_permissions(manage_channels=True)
    async def nuke(self, i: discord.Interaction, salon: discord.TextChannel = None):
        await i.response.defer(ephemeral=True)
        salon = salon or i.channel
        vue = Confirmation()
        await repondre(i, f"Détruire tout l'historique de {salon.mention} ?", view=vue)
        await vue.wait()
        if not vue.ok:
            return await repondre(i, "Annulé.")
        nouveau = await salon.clone(reason=f"Nuke par {i.user}")
        await nouveau.edit(position=salon.position)
        conf = await self.bot.db.config(i.guild_id)
        if conf["logs_id"] == salon.id:
            await self.bot.db.regler(i.guild_id, "logs_id", nouveau.id)
        ancien_nom = salon.name
        await salon.delete(reason=f"Nuke par {i.user}")
        await self.bot.journal(i.guild, "Salon reconstruit", f"#{ancien_nom} par {i.user.mention}")
        await nouveau.send("✦ Ce secteur a été purifié.")


async def setup(bot):
    await bot.add_cog(Salons(bot))
