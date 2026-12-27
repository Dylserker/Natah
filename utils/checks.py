import discord


async def peut_moderer(interaction: discord.Interaction, membre: discord.Member) -> bool:
    """À appeler après interaction.response.defer()."""
    serveur = interaction.guild
    auteur = interaction.user
    refus = None
    if membre == serveur.owner:
        refus = "Impossible de modérer le propriétaire."
    elif auteur != serveur.owner and membre.top_role >= auteur.top_role:
        refus = "Son rôle est égal ou supérieur au tien."
    elif membre.top_role >= serveur.me.top_role:
        refus = "Mon rôle doit être placé au-dessus du sien."
    if refus:
        await interaction.followup.send(refus, ephemeral=True)
    return refus is None