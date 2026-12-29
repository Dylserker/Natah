import logging
import re
import xml.etree.ElementTree as ET

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands, tasks

NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}


async def derniere_video(chaine):
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={chaine}"
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as session:
        async with session.get(url) as reponse:
            if reponse.status != 200:
                return None
            racine = ET.fromstring(await reponse.text())
    return racine.findtext("a:entry/yt:videoId", default="", namespaces=NS)


@app_commands.default_permissions(administrator=True)
class Alertes(commands.GroupCog, group_name="alerte"):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        self.surveiller.start()

    async def cog_unload(self):
        self.surveiller.cancel()

    async def interaction_check(self, i: discord.Interaction):
        return i.user.guild_permissions.administrator

    @app_commands.command(description="Suivre une chaîne YouTube (identifiant UC...)")
    async def youtube(self, i: discord.Interaction, id_chaine: str, salon: discord.TextChannel):
        await i.response.defer(ephemeral=True)
        video = await derniere_video(id_chaine) if re.fullmatch(r"UC[\w-]{22}", id_chaine) else None
        if video is None:
            return await i.followup.send("Chaîne introuvable ou flux indisponible.", ephemeral=True)
        await self.bot.db.executer(
            "REPLACE INTO alertes (guild_id, chaine, salon_id, dernier) VALUES (%s, %s, %s, %s)",
            (i.guild_id, id_chaine, salon.id, video))
        await i.followup.send(f"Alerte active dans {salon.mention}.", ephemeral=True)

    @app_commands.command(description="Ne plus suivre une chaîne")
    async def retirer(self, i: discord.Interaction, id_chaine: str):
        await i.response.defer(ephemeral=True)
        await self.bot.db.executer("DELETE FROM alertes WHERE guild_id=%s AND chaine=%s",
                                   (i.guild_id, id_chaine))
        await i.followup.send("Alerte retirée.", ephemeral=True)

    @tasks.loop(minutes=10)
    async def surveiller(self):
        try:
            for a in await self.bot.db.lire("SELECT * FROM alertes"):
                try:
                    video = await derniere_video(a["chaine"])
                    salon = self.bot.get_channel(a["salon_id"])
                    if not video or video == a["dernier"] or not salon:
                        continue
                    await salon.send(f"📡 Nouvelle transmission : https://youtu.be/{video}")
                    await self.bot.db.executer(
                        "UPDATE alertes SET dernier=%s WHERE guild_id=%s AND chaine=%s",
                        (video, a["guild_id"], a["chaine"]))
                except Exception:
                    logging.exception("Alerte YouTube")
        except Exception:
            logging.exception("Lecture des alertes")

    @surveiller.before_loop
    async def attendre(self):
        await self.bot.wait_until_ready()


async def setup(bot):
    await bot.add_cog(Alertes(bot))
