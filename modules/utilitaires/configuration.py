import discord
from discord import app_commands
from discord.ext import commands

from utils.outils import repondre


@app_commands.default_permissions(administrator=True)
class Configuration(commands.GroupCog, group_name="config"):
    def __init__(self, bot):
        self.bot = bot

    async def interaction_check(self, i: discord.Interaction):
        return i.user.guild_permissions.administrator

    async def role_sur(self, i, role):
        p = role.permissions
        dangereux = any((p.administrator, p.manage_guild, p.manage_roles, p.manage_channels,
                         p.ban_members, p.kick_members, p.manage_messages, p.moderate_members))
        if dangereux or not role.is_assignable():
            await repondre(i, "Rôle refusé : trop puissant ou placé au-dessus du mien.")
            return False
        return True

    @app_commands.command(description="Salon des journaux et signalements (privé)")
    async def logs(self, i: discord.Interaction, salon: discord.TextChannel):
        await i.response.defer(ephemeral=True)
        await self.bot.db.regler(i.guild_id, "logs_id", salon.id)
        await repondre(i, f"Journaux envoyés dans {salon.mention}.")

    @app_commands.command(description="Rôle donné à l'arrivée")
    async def autorole(self, i: discord.Interaction, role: discord.Role):
        await i.response.defer(ephemeral=True)
        if await self.role_sur(i, role):
            await self.bot.db.regler(i.guild_id, "autorole_id", role.id)
            await repondre(i, f"Rôle d'arrivée : {role.name}")

    @app_commands.command(description="Rôle donné par /verify")
    async def verifrole(self, i: discord.Interaction, role: discord.Role):
        await i.response.defer(ephemeral=True)
        if await self.role_sur(i, role):
            await self.bot.db.regler(i.guild_id, "verifrole_id", role.id)
            await repondre(i, f"Rôle de vérification : {role.name}")

    @app_commands.command(description="Ajouter ou retirer un rôle staff")
    async def staffrole(self, i: discord.Interaction, role: discord.Role):
        await i.response.defer(ephemeral=True)
        if role.is_default():
            return await repondre(i, "Impossible avec @everyone.")
        conf = await self.bot.db.config(i.guild_id)
        present = role.id in conf["staff"]
        requete = ("DELETE FROM staff_roles WHERE guild_id=%s AND role_id=%s" if present
                   else "INSERT INTO staff_roles (guild_id, role_id) VALUES (%s, %s)")
        await self.bot.db.executer(requete, (i.guild_id, role.id))
        self.bot.db.cache.pop(i.guild_id, None)
        await repondre(i, f"{role.name} {'retiré du' if present else 'ajouté au'} staff.")

    @app_commands.command(description="Régler les filtres automatiques")
    async def automod(self, i: discord.Interaction, actif: bool, liens: bool = None, antispam: bool = None,
                      max_mentions: app_commands.Range[int, 1, 50] = None,
                      ajouter_mot: app_commands.Range[str, 2, 50] = None,
                      retirer_mot: app_commands.Range[str, 2, 50] = None):
        await i.response.defer(ephemeral=True)
        for colonne, valeur in (("automod", actif), ("liens", liens),
                                ("antispam", antispam), ("max_mentions", max_mentions)):
            if valeur is not None:
                await self.bot.db.regler(i.guild_id, colonne, valeur)
        conf = await self.bot.db.config(i.guild_id)
        mots = set((conf["mots"] or "").split("\n")) - {""}
        if ajouter_mot:
            mots.add(ajouter_mot.lower().strip())
        if retirer_mot:
            mots.discard(retirer_mot.lower().strip())
        await self.bot.db.regler(i.guild_id, "mots", "\n".join(sorted(mots)))
        await repondre(i, f"Automod {'actif' if actif else 'coupé'}. {len(mots)} mot(s) interdit(s).")


async def setup(bot):
    await bot.add_cog(Configuration(bot))
