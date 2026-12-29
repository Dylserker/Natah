import discord
from discord import app_commands
from discord.ext import commands

from utils.checks import staff, peut_moderer
from utils.outils import repondre
from utils.theme import carte, OR


class Dossiers(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(description="Archives d'un Tenno")
    @staff("moderate_members")
    async def sanctions(self, i: discord.Interaction, membre: discord.User):
        await i.response.defer(ephemeral=True)
        lignes = await self.bot.db.lire(
            "SELECT * FROM sanctions WHERE guild_id=%s AND user_id=%s ORDER BY id DESC LIMIT 15",
            (i.guild_id, membre.id))
        texte = "\n".join(
            f"**#{l['id']}** {l['created_at']:%d/%m/%Y} · {l['action']} par <@{l['moderator_id']}> : {l['reason'][:120]}"
            for l in lignes)
        await repondre(i, embed=carte(f"Archives de {membre.name}", texte or "Dossier vierge.", OR))

    async def trouver(self, i, numero):
        lignes = await self.bot.db.lire(
            "SELECT * FROM sanctions WHERE id=%s AND guild_id=%s", (numero, i.guild_id))
        if not lignes:
            await repondre(i, "Dossier introuvable.")
        return lignes[0] if lignes else None

    @app_commands.command(description="Détails d'une sanction")
    @staff("moderate_members")
    async def case(self, i: discord.Interaction, id_sanction: int):
        await i.response.defer(ephemeral=True)
        if l := await self.trouver(i, id_sanction):
            texte = (f"Cible : <@{l['user_id']}>\nPar : <@{l['moderator_id']}>\n"
                     f"Type : {l['action']}\nDate : {l['created_at']:%d/%m/%Y %H:%M}\nMotif : {l['reason']}")
            await repondre(i, embed=carte(f"Dossier #{id_sanction}", texte, OR))

    @app_commands.command(description="Modifier le motif d'une sanction")
    @staff("moderate_members")
    async def reason(self, i: discord.Interaction, id_sanction: int,
                     nouvelle_raison: app_commands.Range[str, 1, 500]):
        await i.response.defer(ephemeral=True)
        if ligne := await self.trouver(i, id_sanction):
            if ligne["user_id"] == i.user.id:
                return await repondre(i, "Tu ne peux pas modifier ton propre dossier.")
            await self.bot.db.executer("UPDATE sanctions SET reason=%s WHERE id=%s", (nouvelle_raison, id_sanction))
            await self.bot.journal(i.guild, f"Motif modifié #{id_sanction}",
                                   f"Par {i.user.mention}\nAvant : {ligne['reason']}\nAprès : {nouvelle_raison}")
            await repondre(i, "Motif mis à jour.")

    @app_commands.command(description="Note interne réservée au staff")
    @staff("moderate_members")
    async def note(self, i: discord.Interaction, membre: discord.User, texte: app_commands.Range[str, 1, 500]):
        await i.response.defer(ephemeral=True)
        numero = await self.bot.db.ajouter(i.guild_id, membre.id, i.user.id, "note", texte)
        await repondre(i, f"Note #{numero} archivée.")

    @app_commands.command(description="Fiche d'un Tenno")
    @staff("moderate_members")
    async def userinfo(self, i: discord.Interaction, membre: discord.Member):
        await i.response.defer(ephemeral=True)
        compte = (await self.bot.db.lire(
            "SELECT COUNT(*) AS n FROM sanctions WHERE guild_id=%s AND user_id=%s AND action='avertissement'",
            (i.guild_id, membre.id)))[0]["n"]
        roles = " ".join(r.mention for r in reversed(membre.roles[1:])) or "Aucun"
        arrivee = discord.utils.format_dt(membre.joined_at, "D") if membre.joined_at else "?"
        texte = (f"ID : `{membre.id}`\nCompte créé : {discord.utils.format_dt(membre.created_at, 'D')}\n"
                 f"Arrivé : {arrivee}\nAvertissements : {compte}\nRôles : {roles[:1500]}")
        await repondre(i, embed=carte(f"Fiche de {membre.display_name}", texte))

    @app_commands.command(description="Changer ou réinitialiser un pseudo")
    @staff("manage_nicknames")
    async def nick(self, i: discord.Interaction, membre: discord.Member,
                   nouveau_pseudo: app_commands.Range[str, 1, 32] = None):
        await i.response.defer(ephemeral=True)
        if await peut_moderer(i, membre):
            await membre.edit(nick=nouveau_pseudo)
            await self.bot.journal(i.guild, "Pseudo modifié", f"{membre.mention} par {i.user.mention}")
            await repondre(i, "Pseudo mis à jour.")


async def setup(bot):
    await bot.add_cog(Dossiers(bot))
