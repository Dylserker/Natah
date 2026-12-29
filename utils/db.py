import os
import warnings
from pathlib import Path

import aiomysql

warnings.filterwarnings("ignore", message=".*already exists")
SCHEMA = Path(__file__).parent.parent / "data" / "schema.sql"


class Database:
    def __init__(self):
        self.pool = None
        self.cache = {}

    async def connect(self):
        self.pool = await aiomysql.create_pool(
            host=os.environ["DB_HOST"], port=int(os.environ["DB_PORT"]),
            user=os.environ["DB_USER"], password=os.environ["DB_PASSWORD"],
            db=os.environ["DB_NAME"], charset="utf8mb4",
            autocommit=True, pool_recycle=3600,
        )
        for requete in SCHEMA.read_text(encoding="utf-8").split(";"):
            if requete.strip():
                await self.executer(requete)

    async def close(self):
        if self.pool:
            self.pool.close()
            await self.pool.wait_closed()

    async def executer(self, requete, valeurs=None):
        """Retourne (lignes, nombre de lignes touchées, dernier id)."""
        async with self.pool.acquire() as connexion:
            async with connexion.cursor(aiomysql.DictCursor) as curseur:
                await curseur.execute(requete, valeurs)
                return await curseur.fetchall(), curseur.rowcount, curseur.lastrowid

    async def lire(self, requete, valeurs=None):
        return (await self.executer(requete, valeurs))[0]

    async def ajouter(self, guild_id, user_id, moderator_id, action, raison):
        return (await self.executer(
            "INSERT INTO sanctions (guild_id, user_id, moderator_id, action, reason) "
            "VALUES (%s, %s, %s, %s, %s)",
            (guild_id, user_id, moderator_id, action, raison[:500])))[2]

    async def config(self, guild_id):
        if guild_id not in self.cache:
            await self.executer("INSERT IGNORE INTO config (guild_id) VALUES (%s)", (guild_id,))
            conf = (await self.lire("SELECT * FROM config WHERE guild_id=%s", (guild_id,)))[0]
            roles = await self.lire("SELECT role_id FROM staff_roles WHERE guild_id=%s", (guild_id,))
            conf["staff"] = {r["role_id"] for r in roles}
            self.cache[guild_id] = conf
        return self.cache[guild_id]

    async def regler(self, guild_id, colonne, valeur):
        # "colonne" vient toujours du code, jamais d'un utilisateur
        await self.config(guild_id)
        await self.executer(f"UPDATE config SET {colonne}=%s WHERE guild_id=%s", (valeur, guild_id))
        self.cache.pop(guild_id, None)
