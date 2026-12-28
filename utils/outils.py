import re
from datetime import timedelta

UNITES = {"s": 1, "m": 60, "h": 3600, "j": 86400, "d": 86400}


def duree(texte):
    """'30s', '10m', '2h', '7j' -> timedelta, sinon None."""
    trouve = re.fullmatch(r"\s*(\d{1,6})\s*([smhjd])\s*", texte.lower())
    if not trouve:
        return None
    return timedelta(seconds=int(trouve[1]) * UNITES[trouve[2]])


async def repondre(interaction, texte=None, **options):
    await interaction.followup.send(texte, ephemeral=True, **options)
