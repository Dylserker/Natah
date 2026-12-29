import logging
import time
from datetime import timedelta

import discord
from discord.ext import commands, tasks

from utils.outils import duree


class Rappel(discord.ui.Modal, title="Programmer un rappel"):
    temps = discord.ui.TextInput(label="Dans combien de temps ? (10m, 2h, 3j)", max_length=8)
    texte = discord.ui.TextInput(label="Message", max_length=500)

    async def on_submit(self, i: discord.Interaction):
        delai = duree(self.temps.value)
        if not delai or delai > timedelta(days=365):
            return await i.response.send_message("Durée invalide (maximum 365j).", ephemeral=True)
        await i.response.defer(ephemeral=True)
        await i.client.db.executer(
            "INSERT INTO rappels (channel_id, user_id, fin, texte) VALUES (%s, %s, %s, %s)",
            (i.channel_id, i.user.id, int(time.time() + delai.total_seconds()), self.texte.value))
        await i.followup.send("Rappel enregistré, Tenno. Il te sera envoyé en MP.", ephemeral=True)


class Rappels(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        self.verifier.start()

    async def cog_unload(self):
        self.verifier.cancel()

    @tasks.loop(seconds=30)
    async def verifier(self):
        try:
            for r in await self.bot.db.lire("SELECT * FROM rappels WHERE fin<=%s", (int(time.time()),)):
                await self.bot.db.executer("DELETE FROM rappels WHERE id=%s", (r["id"],))
                try:
                    utilisateur = await self.bot.fetch_user(r["user_id"])
                    await utilisateur.send(f"⏰ Rappel : {r['texte']}")
                except discord.HTTPException:
                    logging.warning("Rappel non distribué")
        except Exception:
            logging.exception("Rappels")

    @verifier.before_loop
    async def attendre(self):
        await self.bot.wait_until_ready()


async def setup(bot):
    await bot.add_cog(Rappels(bot))
