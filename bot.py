import logging
import os

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

from utils.db import Database
from utils.theme import carte, OR

load_dotenv()
EXTENSIONS = (
    *(f"modules.moderation.{n}" for n in ("sanctions", "dossiers", "salons", "vocal",
                                          "securite", "automod", "journal", "tickets")),
    *(f"modules.accueil.{n}" for n in ("accueil", "roles", "menu_roles")),
    "modules.communaute.jeux",
    "modules.alertes.youtube",
    *(f"modules.utilitaires.{n}" for n in ("configuration", "rappels", "annonces", "menu")),
)


class Natah(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        super().__init__(
            command_prefix=commands.when_mentioned, intents=intents,
            allowed_mentions=discord.AllowedMentions(everyone=False, roles=False),
            allowed_contexts=app_commands.AppCommandContext(
                guild=True, dm_channel=False, private_channel=False),
        )
        self.db = Database()

    async def setup_hook(self):
        await self.db.connect()
        for extension in EXTENSIONS:
            await self.load_extension(extension)
        self.tree.error(self.erreur)
        await self.tree.sync()

    async def journal(self, serveur, titre, texte, couleur=OR):
        conf = await self.db.config(serveur.id)
        salon = serveur.get_channel(conf["logs_id"] or 0)
        if salon:
            try:
                await salon.send(embed=carte(titre, texte, couleur))
            except discord.HTTPException:
                logging.warning("Impossible d'écrire dans le salon de logs")

    async def erreur(self, interaction, error):
        if isinstance(error, app_commands.CommandOnCooldown):
            texte = f"Patiente {error.retry_after:.0f} s, Tenno."
        elif isinstance(error, app_commands.CheckFailure):
            texte = "Accès refusé : ton rang est insuffisant."
        else:
            logging.error("Erreur de commande", exc_info=error)
            texte = "Échec de la mission. Vérifie mes permissions et le terminal."
        if interaction.response.is_done():
            await interaction.followup.send(texte, ephemeral=True)
        else:
            await interaction.response.send_message(texte, ephemeral=True)

    async def on_ready(self):
        print(f"Connecté en tant que {self.user}")

    async def close(self):
        await super().close()
        await self.db.close()


if __name__ == "__main__":
    Natah().run(os.environ["DISCORD_TOKEN"], root_logger=True)
