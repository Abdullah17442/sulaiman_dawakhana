import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from backend.core.database.schema import (
    COLLECTED_VALUE_FIELDS,
    COLLECTION_INDEXES,
    COLLECTION_VALIDATORS,
)
from backend.core.database.setup import DATABASE_NAME, init_database


def make_fake_db(existing: list[str]) -> MagicMock:
    db = MagicMock()
    db.list_collection_names = AsyncMock(return_value=existing)
    db.create_collection = AsyncMock()
    db.command = AsyncMock()
    collections: dict[str, MagicMock] = {}

    def get_collection(name: str) -> MagicMock:
        if name not in collections:
            collection = MagicMock()
            collection.create_index = AsyncMock()
            collections[name] = collection
        return collections[name]

    db.__getitem__.side_effect = get_collection
    db.collections = collections
    return db


class SchemaDefinitionTests(unittest.TestCase):
    def test_defines_exactly_the_approved_collections(self) -> None:
        expected = {
            "conversations",
            "messages",
            "predictions",
            "uploaded_covid_xrays",
            "uploaded_test_reports",
        }
        self.assertEqual(set(COLLECTION_VALIDATORS), expected)
        self.assertEqual(set(COLLECTION_INDEXES), expected)

    def test_database_name_matches_db_structure(self) -> None:
        self.assertEqual(DATABASE_NAME, "covid_ai_chatbot")

    def test_required_fields_match_db_structure(self) -> None:
        expected = {
            "conversations": {"conversation_id", "created_at", "updated_at"},
            "messages": {
                "message_id",
                "conversation_id",
                "role",
                "content",
                "message_type",
                "created_at",
            },
            "predictions": {
                "prediction_id",
                "input_type",
                "model_name",
                "prediction",
                "created_at",
            },
            "uploaded_covid_xrays": {
                "file_id",
                "filename",
                "content_type",
                "file_size",
                "storage_type",
                "created_at",
            },
            "uploaded_test_reports": {
                "file_id",
                "filename",
                "content_type",
                "file_size",
                "storage_type",
                "created_at",
            },
        }
        for name, fields in expected.items():
            schema = COLLECTION_VALIDATORS[name]["$jsonSchema"]
            self.assertEqual(set(schema["required"]), fields, name)

    def test_collected_values_is_optional_and_type_only(self) -> None:
        schema = COLLECTION_VALIDATORS["conversations"]["$jsonSchema"]
        self.assertNotIn("collected_values", schema["required"])
        collected_values = schema["properties"]["collected_values"]
        self.assertEqual(collected_values["bsonType"], "object")
        self.assertNotIn("additionalProperties", collected_values)

        properties = collected_values["properties"]
        self.assertEqual(
            set(properties) - {"confirmation_status"},
            set(COLLECTED_VALUE_FIELDS),
        )
        self.assertEqual(
            properties["sex"]["bsonType"],
            ["string", "int", "long", "double", "null"],
        )
        self.assertEqual(
            properties["age"]["bsonType"],
            ["double", "int", "long", "null"],
        )
        self.assertEqual(properties["confirmation_status"], {"bsonType": "string"})
        for field in COLLECTED_VALUE_FIELDS:
            self.assertNotIn("minimum", properties[field])
            self.assertNotIn("maximum", properties[field])
            self.assertNotIn("enum", properties[field])

    def test_enumerations_match_db_structure(self) -> None:
        def props(name: str) -> dict:
            return COLLECTION_VALIDATORS[name]["$jsonSchema"]["properties"]

        self.assertEqual(props("messages")["role"]["enum"], ["user", "assistant"])
        self.assertEqual(
            props("messages")["message_type"]["enum"],
            ["text", "prediction", "guidance"],
        )
        self.assertEqual(
            props("predictions")["input_type"]["enum"],
            ["image", "text", "symptom"],
        )
        for name in ("uploaded_covid_xrays", "uploaded_test_reports"):
            self.assertEqual(
                props(name)["storage_type"]["enum"], ["temporary", "gridfs"]
            )

    def test_confidence_is_optional_fraction(self) -> None:
        confidence = COLLECTION_VALIDATORS["predictions"]["$jsonSchema"]["properties"][
            "confidence"
        ]
        self.assertIn("null", confidence["bsonType"])
        self.assertEqual((confidence["minimum"], confidence["maximum"]), (0, 1))

    def test_unique_indexes_on_application_ids(self) -> None:
        expected = {
            "conversations": "conversation_id",
            "messages": "message_id",
            "predictions": "prediction_id",
            "uploaded_covid_xrays": "file_id",
            "uploaded_test_reports": "file_id",
        }
        for name, field in expected.items():
            unique = [i for i in COLLECTION_INDEXES[name] if i.get("unique")]
            self.assertEqual(len(unique), 1, name)
            self.assertEqual(unique[0]["keys"], [(field, 1)], name)


class InitDatabaseTests(unittest.IsolatedAsyncioTestCase):
    async def test_main_reads_mongodb_uri_from_central_settings(self) -> None:
        from backend.core.database import setup

        database = MagicMock()
        database.list_collection_names = AsyncMock(return_value=["conversations"])
        client = MagicMock()
        client.__getitem__.return_value = database
        client.close = AsyncMock()

        with (
            patch.object(
                setup,
                "get_settings",
                return_value=SimpleNamespace(mongodb_uri="mongodb://from-settings"),
            ),
            patch.object(setup, "AsyncMongoClient", return_value=client) as client_factory,
            patch.object(setup, "init_database", new_callable=AsyncMock),
        ):
            await setup.main()

        client_factory.assert_called_once_with(
            "mongodb://from-settings",
            serverSelectionTimeoutMS=5000,
        )
        client.close.assert_awaited_once()

    async def test_creates_missing_collections_with_validators(self) -> None:
        db = make_fake_db(existing=[])

        await init_database(db)

        created = {c.args[0]: c.kwargs for c in db.create_collection.await_args_list}
        self.assertEqual(set(created), set(COLLECTION_VALIDATORS))
        for name, kwargs in created.items():
            self.assertEqual(kwargs["validator"], COLLECTION_VALIDATORS[name])
            self.assertEqual(kwargs["validationLevel"], "strict")
            self.assertEqual(kwargs["validationAction"], "error")
        db.command.assert_not_awaited()

    async def test_updates_validators_of_existing_collections(self) -> None:
        db = make_fake_db(existing=["messages"])

        await init_database(db)

        created = {c.args[0] for c in db.create_collection.await_args_list}
        self.assertNotIn("messages", created)
        db.command.assert_awaited_once_with(
            {
                "collMod": "messages",
                "validator": COLLECTION_VALIDATORS["messages"],
                "validationLevel": "strict",
                "validationAction": "error",
            }
        )

    async def test_refreshes_conversation_validator_on_existing_collection(self) -> None:
        db = make_fake_db(existing=["conversations"])

        await init_database(db)

        db.command.assert_any_await(
            {
                "collMod": "conversations",
                "validator": COLLECTION_VALIDATORS["conversations"],
                "validationLevel": "strict",
                "validationAction": "error",
            }
        )
        self.assertNotIn(
            "conversations",
            {call.args[0] for call in db.create_collection.await_args_list},
        )

    async def test_renames_the_old_upload_collection_and_keeps_its_records(self) -> None:
        db = make_fake_db(existing=["uploaded_files"])
        db["uploaded_files"].rename = AsyncMock()

        await init_database(db)

        db["uploaded_files"].rename.assert_awaited_once_with("uploaded_covid_xrays")
        created = {c.args[0] for c in db.create_collection.await_args_list}
        self.assertNotIn("uploaded_covid_xrays", created)
        self.assertIn("uploaded_test_reports", created)

    async def test_does_not_rename_over_an_existing_xray_collection(self) -> None:
        db = make_fake_db(existing=["uploaded_files", "uploaded_covid_xrays"])
        db["uploaded_files"].rename = AsyncMock()

        await init_database(db)

        db["uploaded_files"].rename.assert_not_awaited()

    async def test_creates_every_index(self) -> None:
        db = make_fake_db(existing=[])

        await init_database(db)

        for name, indexes in COLLECTION_INDEXES.items():
            calls = db.collections[name].create_index.await_args_list
            self.assertEqual(len(calls), len(indexes), name)
            for call, index in zip(calls, indexes):
                self.assertEqual(call.args[0], index["keys"])
                self.assertEqual(call.kwargs["name"], index["name"])
                self.assertEqual(call.kwargs["unique"], index.get("unique", False))


if __name__ == "__main__":
    unittest.main()
