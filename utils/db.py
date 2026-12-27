import os
from pathlib import Path

import aiomysql

SCHEMA = Path(__file__).parent.parent / "data" / "schema.sql"


class Database:
    def __init__(self):
        self.pool = None

    async def connect(self):
        self.pool = await aiomysql.create_pool(
            host=os.environ["DB_HOST"],
            port=int(os.environ["DB_PORT"]),
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            db=os.environ["DB_NAME"],
            charset="utf8mb4",
            autocommit=True,
            pool_recycle=3600,
        )
        await self._execute(SCHEMA.read_text(encoding="utf-8"))

    async def close(self):
        if self.pool:
            self.pool.close()
            await self.pool.wait_closed()

    async def _execute(self, requete, valeurs=None):
        async with self.pool.acquire() as connexion:
            async with connexion.cursor() as curseur:
                await curseur.execute(requete, valeurs)
                return await curseur.fetchall()

    async def ajouter(self, guild_id, user_id, moderator_id, action, raison):
        await self._execute(
            "INSERT INTO sanctions (guild_id, user_id, moderator_id, action, reason) "
            "VALUES (%s, %s, %s, %s, %s)",
            (guild_id, user_id, moderator_id, action, raison),
        )

    async def historique(self, guild_id, user_id, limite=10):
        return await self._execute(
            "SELECT id, action, reason, moderator_id, created_at FROM sanctions "
            "WHERE guild_id = %s AND user_id = %s ORDER BY id DESC LIMIT %s",
            (guild_id, user_id, limite),
        )