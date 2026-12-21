"""Create the MongoDB collections, validators and indexes.

Safe to run repeatedly: collections with an old name are renamed, missing
collections are created, existing ones get their validator refreshed, and
indexes that already exist are left alone.

Usage: reads MONGODB_URI from the process environment or backend/.env.

    python -m backend.core.database.setup
"""

import asyncio
from typing import Any

from pymongo import AsyncMongoClient

from backend.core.settings import get_settings
from backend.core.database.schema import COLLECTION_INDEXES, COLLECTION_VALIDATORS

DATABASE_NAME = "covid_ai_chatbot"
VALIDATION_OPTIONS = {"validationLevel": "strict", "validationAction": "error"}
RENAMED_COLLECTIONS = {"uploaded_files": "uploaded_covid_xrays"}


async def init_database(db: Any) -> None:
    existing = set(await db.list_collection_names())

    for old_name, new_name in RENAMED_COLLECTIONS.items():
        if old_name in existing and new_name not in existing:
            # A rename keeps the existing records and indexes.
            await db[old_name].rename(new_name)
            existing.remove(old_name)
            existing.add(new_name)

    for name, validator in COLLECTION_VALIDATORS.items():
        if name in existing:
            await db.command({"collMod": name, "validator": validator, **VALIDATION_OPTIONS})
        else:
            await db.create_collection(name, validator=validator, **VALIDATION_OPTIONS)

    for name, indexes in COLLECTION_INDEXES.items():
        for index in indexes:
            await db[name].create_index(
                index["keys"],
                name=index["name"],
                unique=index.get("unique", False),
            )


async def main() -> None:
    mongodb_uri = get_settings().mongodb_uri
    if not mongodb_uri:
        raise SystemExit("MONGODB_URI must be set before running the database setup")

    client: AsyncMongoClient = AsyncMongoClient(mongodb_uri, serverSelectionTimeoutMS=5000)
    try:
        db = client[DATABASE_NAME]
        await init_database(db)
        names = sorted(await db.list_collection_names())
        print(f"Database '{DATABASE_NAME}' ready with collections: {', '.join(names)}")
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
