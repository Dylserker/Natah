import discord

OR = 0xC9A45C      # Orokin
CYAN = 0x3FC1C9    # Lotus
ROUGE = 0xB3202A   # Stalker


def carte(titre, texte="", couleur=CYAN):
    embed = discord.Embed(title=f"✦ {titre}", description=texte[:4000], color=couleur,
                          timestamp=discord.utils.utcnow())
    embed.set_footer(text="Natah · Système de surveillance Tenno")
    return embed
