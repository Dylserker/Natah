import random
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands


def lancer_de():
    return f"🎲 Le Void a choisi : **{random.randint(1, 6)}**"


def pile_ou_face():
    return f"🪙 **{random.choice(['Pile', 'Face'])}**"


class Sondage(discord.ui.Modal, title="Sondage Tenno"):
    question = discord.ui.TextInput(label="Question", max_length=300)
    choix = discord.ui.TextInput(label="Choix (un par ligne, 2 à 10)", style=discord.TextStyle.paragraph,
                                 max_length=500)

    async def on_submit(self, i: discord.Interaction):
        lignes = [l.strip()[:55] for l in self.choix.value.splitlines() if l.strip()]
        droits = i.channel.permissions_for(i.user)
        if not (droits.send_messages and droits.send_polls):
            return await i.response.send_message("Tu ne peux pas créer de sondage ici.", ephemeral=True)
        if not 2 <= len(lignes) <= 10:
            return await i.response.send_message("Il faut entre 2 et 10 choix.", ephemeral=True)
        sondage = discord.Poll(question=self.question.value, duration=timedelta(hours=24))
        for ligne in lignes:
            sondage.add_answer(text=ligne)
        await i.response.send_message(poll=sondage)


class Jeux(commands.Cog):
    @app_commands.command(description="Lancer un dé")
    async def de(self, i: discord.Interaction):
        await i.response.send_message(lancer_de())

    @app_commands.command(description="Pile ou face")
    async def piece(self, i: discord.Interaction):
        await i.response.send_message(pile_ou_face())

    @app_commands.command(description="Créer un sondage de 24 h")
    async def sondage(self, i: discord.Interaction):
        await i.response.send_modal(Sondage())


async def setup(bot):
    await bot.add_cog(Jeux())
