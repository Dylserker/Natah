import logging
import os

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

from utils.db import Database

load_dotenv()
EXTENSIONS = ("cogs.moderation", "cogs.accueil", "cogs.journal", "cogs.roles")


class Bot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        super().__init__(command_prefix=commands.when_mentioned, intents=intents)
        self.db = Database()

    async def setup_hook(self):
        await self.db.connect()
        for extension in EXTENSIONS:
            await self.load_extension(extension)
        self.tree.error(self.erreur_commande)
        await self.tree.sync()

    async def erreur_commande(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        logging.error("Erreur de commande", exc_info=error)
        texte = "La commande a échoué. Regarde le terminal."
        if interaction.response.is_done():
            await interaction.followup.send(texte, ephemeral=True)
        else:
            await interaction.response.send_message(texte, ephemeral=True)

    async def on_ready(self):
        print(f"Connecté en tant que {self.user}")

    async def close(self):
        await super().close()
        await self.db.close()


Bot().run(os.environ["DISCORD_TOKEN"], root_logger=True)