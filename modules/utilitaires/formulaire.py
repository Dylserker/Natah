"""Transforme une commande "/" existante en boutons, listes et formulaire."""
import inspect

import discord
from discord import AppCommandOptionType as Type, app_commands

CHOIX = (Type.user, Type.channel, Type.role)


async def refuser(i, texte):
    if i.response.is_done():
        await i.followup.send(texte, ephemeral=True)
    else:
        await i.response.send_message(texte, ephemeral=True)


async def autorise(i, commande):
    """Mêmes contrôles que la commande "/" : indispensable avec des boutons."""
    requis = commande.default_permissions or getattr(commande.parent, "default_permissions", None)
    if requis and not i.user.guild_permissions.is_superset(requis):
        return False
    return await commande._check_can_run(i)


async def executer(i, commande, valeurs):
    try:
        if not await autorise(i, commande):
            return await refuser(i, "Accès refusé : ton rang est insuffisant.")
        await commande.callback(commande.binding, i, **valeurs)
    except app_commands.AppCommandError as erreur:
        await i.client.erreur(i, erreur)
    except Exception as erreur:
        await i.client.erreur(i, app_commands.CommandInvokeError(commande, erreur))


async def lancer(i, commande, valeurs=None, restants=None):
    valeurs = valeurs or {}
    if restants is None:
        restants = [p for p in commande.parameters if p.type in CHOIX]
    if restants:
        vue = discord.ui.View(timeout=120)
        vue.add_item(Liste(commande, valeurs, restants))
        if not restants[0].required:
            vue.add_item(Passer(commande, valeurs, restants))
        return await i.response.send_message(
            f"`/{commande.qualified_name}` : choisis **{restants[0].name}**", view=vue, ephemeral=True)
    champs = [p for p in commande.parameters if p.type not in CHOIX]
    if champs:
        return await i.response.send_modal(Formulaire(commande, valeurs, champs[:5]))
    await executer(i, commande, valeurs)


class Liste:
    def __new__(cls, commande, valeurs, restants):
        param = restants[0]
        if param.type == Type.user:
            liste = discord.ui.UserSelect(placeholder=param.name)
        elif param.type == Type.role:
            liste = discord.ui.RoleSelect(placeholder=param.name)
        else:
            liste = discord.ui.ChannelSelect(
                placeholder=param.name, channel_types=param.channel_types or [discord.ChannelType.text])

        async def choisir(i):
            valeur = liste.values[0]
            if param.type == Type.channel:
                valeur = i.guild.get_channel(valeur.id)
            attendu = inspect.signature(commande.callback).parameters[param.name].annotation
            if attendu is discord.Member and not isinstance(valeur, discord.Member):
                return await refuser(i, "Ce compte n'est pas sur le serveur.")
            await lancer(i, commande, {**valeurs, param.name: valeur}, restants[1:])

        liste.callback = choisir
        return liste


class Passer(discord.ui.Button):
    def __init__(self, commande, valeurs, restants):
        super().__init__(label="Passer")
        self.suite = (commande, valeurs, restants[1:])

    async def callback(self, i):
        await lancer(i, *self.suite)


class Formulaire(discord.ui.Modal):
    def __init__(self, commande, valeurs, params):
        super().__init__(title=f"/{commande.qualified_name}"[:45])
        self.commande, self.valeurs, self.champs = commande, valeurs, []
        for p in params:
            aide = "oui / non" if p.type == Type.boolean else None
            longue = p.name in ("raison", "nouvelle_raison", "texte", "liste_ids")
            champ = discord.ui.TextInput(
                label=p.name.replace("_", " ")[:45], required=p.required, placeholder=aide,
                max_length=1000 if p.name == "liste_ids" else 500,
                style=discord.TextStyle.paragraph if longue else discord.TextStyle.short)
            self.add_item(champ)
            self.champs.append((p, champ))

    async def on_submit(self, i):
        valeurs = dict(self.valeurs)
        for p, champ in self.champs:
            texte = champ.value.strip()
            if not texte:
                continue
            if p.type == Type.boolean:
                if texte.lower() not in ("oui", "non"):
                    return await refuser(i, f"{p.name} : réponds oui ou non.")
                valeur, taille = texte.lower() == "oui", None
            elif p.type == Type.integer:
                if not texte.isdecimal():
                    return await refuser(i, f"{p.name} : entre un nombre.")
                valeur = taille = int(texte)
            else:
                valeur, taille = texte, len(texte)
            if taille is not None and (
                    (p.min_value is not None and taille < p.min_value)
                    or (p.max_value is not None and taille > p.max_value)):
                return await refuser(i, f"{p.name} : entre {p.min_value} et {p.max_value}.")
            valeurs[p.name] = valeur
        await executer(i, self.commande, valeurs)
