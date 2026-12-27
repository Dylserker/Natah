import discord
from discord import app_commands
from discord.ext import commands


class Journal(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(description="Voir les 10 dernières sanctions d'un membre")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    async def historique(self, interaction: discord.Interaction, membre: discord.User):
        await interaction.response.defer(ephemeral=True)
        lignes = await self.bot.db.historique(interaction.guild_id, membre.id)
        texte = "\n".join(
            f"#{numero} {date:%d/%m/%Y} {action} par <@{moderateur}> : {raison[:100]}"
            for numero, action, raison, moderateur, date in lignes
        )
        await interaction.followup.send(
            texte or "Aucune sanction.",
            ephemeral=True,
            allowed_mentions=discord.AllowedMentions.none(),
        )


async def setup(bot):
    await bot.add_cog(Journal(bot))