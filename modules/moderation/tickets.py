import discord
from discord import app_commands
from discord.ext import commands

from utils.checks import est_staff
from utils.theme import carte, OR


async def ouvrir_ticket(i: discord.Interaction):
    await i.response.defer(ephemeral=True)
    marque = f"ticket:{i.user.id}"
    existant = discord.utils.get(i.guild.text_channels, topic=marque)
    if existant:
        return await i.followup.send(f"Ton ticket existe déjà : {existant.mention}", ephemeral=True)
    ouvert = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
    droits = {i.guild.default_role: discord.PermissionOverwrite(view_channel=False),
              i.user: ouvert, i.guild.me: ouvert}
    conf = await i.client.db.config(i.guild_id)
    for role_id in conf["staff"]:
        if role := i.guild.get_role(role_id):
            droits[role] = ouvert
    salon = await i.guild.create_text_channel(
        f"ticket-{i.user.name}", topic=marque, overwrites=droits,
        category=getattr(i.channel, "category", None))
    await salon.send(i.user.mention, embed=carte("Transmission ouverte", "Explique ta demande, Tenno.", OR),
                     view=Fermeture())
    await i.followup.send(f"Ticket créé : {salon.mention}", ephemeral=True)


class Fermeture(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Fermer le ticket", style=discord.ButtonStyle.danger, custom_id="natah:fermer")
    async def fermer(self, i: discord.Interaction, bouton: discord.ui.Button):
        sujet = i.channel.topic or ""
        if not sujet.startswith("ticket:"):
            return await i.response.send_message("Ce salon n'est pas un ticket.", ephemeral=True)
        if sujet != f"ticket:{i.user.id}" and not await est_staff(i.client, i.user, "manage_channels"):
            return await i.response.send_message("Accès refusé.", ephemeral=True)
        await i.response.send_message("Fermeture…", ephemeral=True)
        await i.client.journal(i.guild, "Ticket fermé", f"#{i.channel.name} par {i.user.mention}")
        await i.channel.delete()


class Panneau(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Ouvrir un ticket", emoji="🎫", style=discord.ButtonStyle.primary,
                       custom_id="natah:ticket")
    async def ouvrir(self, i: discord.Interaction, bouton: discord.ui.Button):
        await ouvrir_ticket(i)


class Tickets(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        self.bot.add_view(Panneau())
        self.bot.add_view(Fermeture())

    @app_commands.command(description="Publier le panneau des tickets ici")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.default_permissions(administrator=True)
    async def panneau_tickets(self, i: discord.Interaction):
        await i.response.defer(ephemeral=True)
        await i.channel.send(embed=carte("Besoin du Lotus ?", "Ouvre un ticket privé avec le staff.", OR),
                             view=Panneau())
        await i.followup.send("Panneau publié.", ephemeral=True)


async def setup(bot):
    await bot.add_cog(Tickets(bot))
