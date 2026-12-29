import discord
from discord import app_commands
from discord.ext import commands

from utils.checks import staff, peut_moderer
from utils.outils import repondre


class Vocal(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def agir(self, i, membre, nom, raison="Aucune", **changements):
        await i.response.defer(ephemeral=True)
        if not await peut_moderer(i, membre):
            return
        if not membre.voice:
            return await repondre(i, "Ce Tenno n'est pas en vocal.")
        await membre.edit(reason=raison, **changements)
        await self.bot.journal(i.guild, nom, f"{membre.mention} par {i.user.mention}\nMotif : {raison}")
        await repondre(i, f"{nom} : {membre.mention}")

    @app_commands.command(description="Couper le micro")
    @staff("mute_members")
    async def voicemute(self, i: discord.Interaction, membre: discord.Member, raison: str = "Aucune"):
        await self.agir(i, membre, "Micro coupé", raison, mute=True)

    @app_commands.command(description="Réactiver le micro")
    @staff("mute_members")
    async def voiceunmute(self, i: discord.Interaction, membre: discord.Member):
        await self.agir(i, membre, "Micro réactivé", mute=False)

    @app_commands.command(description="Couper le casque")
    @staff("deafen_members")
    async def deafen(self, i: discord.Interaction, membre: discord.Member, raison: str = "Aucune"):
        await self.agir(i, membre, "Casque coupé", raison, deafen=True)

    @app_commands.command(description="Rétablir le casque")
    @staff("deafen_members")
    async def undeafen(self, i: discord.Interaction, membre: discord.Member):
        await self.agir(i, membre, "Casque rétabli", deafen=False)

    @app_commands.command(description="Déconnecter du vocal")
    @staff("move_members")
    async def voicekick(self, i: discord.Interaction, membre: discord.Member, raison: str = "Aucune"):
        await self.agir(i, membre, "Extraction vocale", raison, voice_channel=None)

    @app_commands.command(description="Déplacer vers un autre salon vocal")
    @staff("move_members")
    async def move(self, i: discord.Interaction, membre: discord.Member, salon: discord.VoiceChannel):
        droits = salon.permissions_for(i.user)
        if not (droits.view_channel and droits.connect):
            return await i.response.send_message("Tu n'as pas accès à ce salon.", ephemeral=True)
        await self.agir(i, membre, "Transfert", voice_channel=salon)


async def setup(bot):
    await bot.add_cog(Vocal(bot))
