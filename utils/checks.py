import discord
from discord import app_commands


async def est_staff(bot, membre, permission):
    if getattr(membre.guild_permissions, permission):
        return True
    conf = await bot.db.config(membre.guild.id)
    return any(role.id in conf["staff"] for role in membre.roles)


def staff(permission):
    """Autorise la permission Discord indiquée OU un rôle staff."""
    async def predicat(interaction: discord.Interaction):
        return await est_staff(interaction.client, interaction.user, permission)
    return app_commands.check(predicat)


async def peut_moderer(interaction: discord.Interaction, membre) -> bool:
    """À appeler après interaction.response.defer()."""
    serveur, auteur = interaction.guild, interaction.user
    refus = None
    if membre.id in (serveur.owner_id, serveur.me.id, auteur.id):
        refus = "Cible protégée."
    elif isinstance(membre, discord.Member):
        if auteur.id != serveur.owner_id and membre.top_role >= auteur.top_role:
            refus = "Son rang est égal ou supérieur au tien, Tenno."
        elif membre.top_role >= serveur.me.top_role:
            refus = "Mon rôle doit être placé au-dessus du sien."
    if refus:
        await interaction.followup.send(refus, ephemeral=True)
    return refus is None
