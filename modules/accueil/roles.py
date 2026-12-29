import discord
from discord import app_commands
from discord.ext import commands

from utils.checks import peut_moderer

# Du plus bas au plus haut : mets les noms EXACTS de tes rôles
GRADES = ["Membre", "Helper", "Modérateur", "Admin"]


class Roles(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def changer_grade(self, interaction, membre, sens):
        await interaction.response.defer(ephemeral=True)

        async def repondre(texte):
            await interaction.followup.send(texte, ephemeral=True)

        if not await peut_moderer(interaction, membre):
            return

        serveur = interaction.guild
        echelle = [discord.utils.get(serveur.roles, name=nom) for nom in GRADES]
        if None in echelle:
            return await repondre("Un rôle de GRADES n'existe pas sur le serveur.")

        actuel = max((i for i, role in enumerate(echelle) if role in membre.roles), default=-1)
        nouveau = actuel + sens
        if nouveau >= len(echelle):
            return await repondre("Ce membre a déjà le grade le plus haut.")
        if actuel == -1 and sens < 0:
            return await repondre("Ce membre n'a aucun grade.")

        # Tous les rôles à ajouter ou retirer doivent être sous l'auteur et le bot
        a_ajouter = echelle[nouveau] if nouveau >= 0 else None
        a_retirer = [r for r in echelle if r in membre.roles and r != a_ajouter]
        for role in a_retirer + ([a_ajouter] if a_ajouter else []):
            if role >= serveur.me.top_role:
                return await repondre(f"Place mon rôle au-dessus de {role.name}.")
            if interaction.user != serveur.owner and role >= interaction.user.top_role:
                return await repondre(f"Tu ne peux pas gérer le rôle {role.name}.")

        if a_ajouter:
            await membre.add_roles(a_ajouter)
        if a_retirer:
            await membre.remove_roles(*a_retirer)

        action = "promotion" if sens > 0 else "rétrogradation"
        grade = a_ajouter.name if a_ajouter else "aucun grade"
        await self.bot.db.ajouter(serveur.id, membre.id, interaction.user.id, action, grade)
        await repondre(f"{action.capitalize()} : {membre} → {grade}")

    @app_commands.command(description="Monter un membre d'un grade")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_roles=True)
    async def promouvoir(self, interaction: discord.Interaction, membre: discord.Member):
        await self.changer_grade(interaction, membre, 1)

    @app_commands.command(description="Descendre un membre d'un grade")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_roles=True)
    async def retrograder(self, interaction: discord.Interaction, membre: discord.Member):
        await self.changer_grade(interaction, membre, -1)


async def setup(bot):
    await bot.add_cog(Roles(bot))
