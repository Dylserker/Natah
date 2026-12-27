from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands

from utils.checks import peut_moderer

Raison = app_commands.Range[str, 1, 500]


class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def terminer(self, interaction, membre, action, raison):
        await self.bot.db.ajouter(interaction.guild_id, membre.id, interaction.user.id, action, raison)
        await interaction.followup.send(f"{action} : {membre}", ephemeral=True)

    @app_commands.command(description="Vérifier que le bot répond")
    async def ping(self, interaction: discord.Interaction):
        await interaction.response.send_message("Pong !", ephemeral=True)

    @app_commands.command(description="Avertir un membre")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    async def avertir(self, interaction: discord.Interaction, membre: discord.Member, raison: Raison):
        await interaction.response.defer(ephemeral=True)
        if await peut_moderer(interaction, membre):
            await self.terminer(interaction, membre, "avertissement", raison)

    @app_commands.command(description="Expulser un membre")
    @app_commands.guild_only()
    @app_commands.default_permissions(kick_members=True)
    async def expulser(self, interaction: discord.Interaction, membre: discord.Member, raison: Raison = "Aucune"):
        await interaction.response.defer(ephemeral=True)
        if await peut_moderer(interaction, membre):
            await membre.kick(reason=raison)
            await self.terminer(interaction, membre, "expulsion", raison)

    @app_commands.command(description="Bannir un membre")
    @app_commands.guild_only()
    @app_commands.default_permissions(ban_members=True)
    async def bannir(self, interaction: discord.Interaction, membre: discord.Member, raison: Raison = "Aucune"):
        await interaction.response.defer(ephemeral=True)
        if await peut_moderer(interaction, membre):
            await membre.ban(reason=raison)
            await self.terminer(interaction, membre, "bannissement", raison)

    @app_commands.command(description="Rendre un membre muet")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    async def muet(self, interaction: discord.Interaction, membre: discord.Member,
                   minutes: app_commands.Range[int, 1, 40320], raison: Raison = "Aucune"):
        await interaction.response.defer(ephemeral=True)
        if await peut_moderer(interaction, membre):
            await membre.timeout(timedelta(minutes=minutes), reason=raison)
            await self.terminer(interaction, membre, "muet", raison)

    @app_commands.command(description="Rendre la parole à un membre")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    async def demuet(self, interaction: discord.Interaction, membre: discord.Member):
        await interaction.response.defer(ephemeral=True)
        if await peut_moderer(interaction, membre):
            await membre.timeout(None)
            await self.terminer(interaction, membre, "demuet", "Aucune")

    @app_commands.command(description="Supprimer des messages")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    async def supprimer(self, interaction: discord.Interaction, nombre: app_commands.Range[int, 1, 100]):
        await interaction.response.defer(ephemeral=True)
        effaces = await interaction.channel.purge(limit=nombre)
        await interaction.followup.send(f"{len(effaces)} message(s) supprimé(s).", ephemeral=True)


async def setup(bot):
    await bot.add_cog(Moderation(bot))