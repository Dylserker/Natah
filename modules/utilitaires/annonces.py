import discord
from discord.ext import commands

from utils.theme import carte, OR


class Annonce(discord.ui.Modal, title="Annonce du Lotus"):
    titre = discord.ui.TextInput(label="Titre", max_length=200)
    texte = discord.ui.TextInput(label="Texte", style=discord.TextStyle.paragraph, max_length=2000)

    async def on_submit(self, i: discord.Interaction):
        if not i.channel.permissions_for(i.user).manage_messages:
            return await i.response.send_message("Accès refusé.", ephemeral=True)
        await i.response.defer(ephemeral=True)
        await i.channel.send(embed=carte(self.titre.value, self.texte.value, OR))
        await i.followup.send("Annonce publiée.", ephemeral=True)


class Annonces(commands.Cog):
    pass


async def setup(bot):
    await bot.add_cog(Annonces())
