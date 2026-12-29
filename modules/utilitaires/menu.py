import discord
from discord import app_commands
from discord.ext import commands

from modules.moderation.tickets import ouvrir_ticket
from modules.utilitaires.annonces import Annonce
from modules.utilitaires.formulaire import lancer
from modules.utilitaires.rappels import Rappel
from utils.theme import carte, OR

# Chaque entrée : (titre, emoji, liste des commandes affichées en boutons)
PAGES = {
    "moderation": ("Modération et assistance", "🛡️", []),
    "sanctions": ("Sanctions", "⚔️", ["warn", "unwarn", "clearwarns", "timeout", "untimeout",
                                      "kick", "ban", "tempban", "softban", "unban"]),
    "dossiers": ("Dossiers", "📁", ["sanctions", "case", "reason", "note", "userinfo", "nick"]),
    "salons": ("Salons", "💬", ["clear", "slowmode", "lock", "unlock", "nuke"]),
    "vocal": ("Vocal", "🎙️", ["voicemute", "voiceunmute", "deafen", "undeafen", "voicekick", "move"]),
    "securite": ("Sécurité et assistance", "🚨", ["raidmode", "massban", "verify", "report",
                                                 "panneau_tickets"]),
    "accueil": ("Accueil et rôles", "🚪", ["config autorole", "config verifrole", "verify",
                                           "menu_roles", "promouvoir", "retrograder"]),
    "communaute": ("Communauté et jeux", "🎲", ["de", "piece", "sondage"]),
    "alertes": ("Alertes sociales", "📡", ["alerte youtube", "alerte retirer"]),
    "utilitaires": ("Utilitaires et automatisation", "⚙️", ["config logs", "config staffrole",
                                                            "config automod"]),
}
PRINCIPALES = ("moderation", "accueil", "communaute", "alertes", "utilitaires")
SOUS_PAGES = ("sanctions", "dossiers", "salons", "vocal", "securite")


async def fenetre_rappel(i):
    await i.response.send_modal(Rappel())


async def fenetre_annonce(i):
    await i.response.send_modal(Annonce())


EXTRAS = {
    "moderation": [("Ouvrir un ticket", ouvrir_ticket)],
    "utilitaires": [("Rappel", fenetre_rappel), ("Annonce", fenetre_annonce)],
}


class Bouton(discord.ui.Button):
    def __init__(self, action, **options):
        super().__init__(**options)
        self.action = action

    async def callback(self, i: discord.Interaction):
        await self.action(i)


def trouver(bot, nom):
    groupe, _, sous = nom.partition(" ")
    commande = bot.tree.get_command(groupe)
    return commande.get_command(sous) if sous else commande


def page_accueil():
    vue = discord.ui.View(timeout=600)
    for cle in PRINCIPALES:
        nom, emoji, _ = PAGES[cle]
        vue.add_item(Bouton(lambda i, c=cle: ouvrir(i, c), label=nom, emoji=emoji,
                            style=discord.ButtonStyle.primary))
    return carte("Console Natah", "Choisis un système, Tenno.", OR), vue


def page(bot, cle):
    nom, emoji, noms = PAGES[cle]
    vue = discord.ui.View(timeout=600)
    if cle == "moderation":
        for sous in SOUS_PAGES:
            titre, icone, _ = PAGES[sous]
            vue.add_item(Bouton(lambda i, c=sous: ouvrir(i, c), label=titre, emoji=icone,
                                style=discord.ButtonStyle.primary))
    for n in noms:
        commande = trouver(bot, n)
        vue.add_item(Bouton(lambda i, c=commande: lancer(i, c), label=f"/{n}"))
    for libelle, action in EXTRAS.get(cle, []):
        vue.add_item(Bouton(action, label=libelle, style=discord.ButtonStyle.success))
    parent = "moderation" if cle in SOUS_PAGES else None
    vue.add_item(Bouton(lambda i: ouvrir(i, parent), label="Retour", emoji="↩️", row=4))
    return carte(f"{emoji} {nom}", "Choisis une action."), vue


async def ouvrir(i, cle):
    embed, vue = page(i.client, cle) if cle else page_accueil()
    await i.response.edit_message(embed=embed, view=vue)


class Menu(commands.Cog):
    @app_commands.command(description="Ouvrir la console Natah")
    async def natah(self, i: discord.Interaction):
        embed, vue = page_accueil()
        await i.response.send_message(embed=embed, view=vue, ephemeral=True)


async def setup(bot):
    await bot.add_cog(Menu())