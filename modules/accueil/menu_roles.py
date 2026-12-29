import discord
from discord import app_commands
from discord.ext import commands

from utils.theme import carte


def role_sur(role):
    p = role.permissions
    return role.is_assignable() and not any((
        p.administrator, p.manage_guild, p.manage_roles, p.manage_channels, p.ban_members,
        p.kick_members, p.manage_messages, p.moderate_members, p.mention_everyone, p.manage_webhooks))


class BoutonRole(discord.ui.DynamicItem[discord.ui.Button], template=r"natah:role:(?P<id>\d+)"):
    def __init__(self, role_id, nom="Rôle"):
        super().__init__(discord.ui.Button(label=nom[:80], custom_id=f"natah:role:{role_id}",
                                           style=discord.ButtonStyle.secondary))
        self.role_id = role_id

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["id"]), item.label)

    async def callback(self, i: discord.Interaction):
        await i.response.defer(ephemeral=True)
        role = i.guild.get_role(self.role_id)
        if not role or not role_sur(role):
            return await i.followup.send("Ce rôle n'est pas disponible.", ephemeral=True)
        if role in i.user.roles:
            await i.user.remove_roles(role)
            texte = f"Rôle retiré : {role.name}"
        else:
            await i.user.add_roles(role)
            texte = f"Rôle obtenu : {role.name}"
        await i.followup.send(texte, ephemeral=True)


class MenuRoles(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        self.bot.add_dynamic_items(BoutonRole)

    @app_commands.command(description="Publier un menu de rôles à boutons")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.default_permissions(administrator=True)
    async def menu_roles(self, i: discord.Interaction, role1: discord.Role,
                         role2: discord.Role = None, role3: discord.Role = None):
        await i.response.defer(ephemeral=True)
        roles = list(dict.fromkeys(r for r in (role1, role2, role3) if r))
        if not all(role_sur(r) for r in roles):
            return await i.followup.send("Un rôle est trop puissant ou au-dessus du mien.", ephemeral=True)
        vue = discord.ui.View(timeout=None)
        for role in roles:
            vue.add_item(BoutonRole(role.id, role.name))
        await i.channel.send(embed=carte("Choisis ta voie", "Clique pour prendre ou retirer un rôle."), view=vue)
        await i.followup.send("Menu publié.", ephemeral=True)


async def setup(bot):
    await bot.add_cog(MenuRoles(bot))
