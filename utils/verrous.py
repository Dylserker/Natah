import discord


async def verrouiller(bot, salon, raison):
    """Ferme un salon ouvert et mémorise ses réglages. Retourne True si fait."""
    tous = salon.guild.default_role
    droits = salon.permissions_for(tous)
    if not droits.view_channel or not droits.send_messages:
        return False
    regles = salon.overwrites_for(tous)
    moi = salon.overwrites_for(salon.guild.me)
    moi.update(send_messages=True)
    await salon.set_permissions(salon.guild.me, overwrite=moi, reason=raison)
    await bot.db.executer(
        "INSERT IGNORE INTO verrous (channel_id, guild_id, envoyer, fils) VALUES (%s, %s, %s, %s)",
        (salon.id, salon.guild.id, regles.send_messages, regles.send_messages_in_threads))
    regles.update(send_messages=False, send_messages_in_threads=False)
    await salon.set_permissions(tous, overwrite=regles, reason=raison)
    return True


async def deverrouiller(bot, salon):
    lignes = await bot.db.lire("SELECT * FROM verrous WHERE channel_id=%s", (salon.id,))
    if not lignes:
        return False
    tous = salon.guild.default_role
    regles = salon.overwrites_for(tous)
    ancien = lambda v: None if v is None else bool(v)
    regles.update(send_messages=ancien(lignes[0]["envoyer"]),
                  send_messages_in_threads=ancien(lignes[0]["fils"]))
    await salon.set_permissions(tous, overwrite=regles)
    await bot.db.executer("DELETE FROM verrous WHERE channel_id=%s", (salon.id,))
    return True
