"""MongoDB repository skeletons for application collections."""

from datetime import datetime, timezone
from typing import Any, Iterable

from pymongo import ReturnDocument

from backend.core.database.schema import COLLECTED_VALUE_FIELDS


def _all_collected_values_present() -> dict[str, Any]:
    return {
        "$and": [
            {
                "$ne": [
                    {"$ifNull": [f"$collected_values.{name}", None]},
                    None,
                ]
            }
            for name in COLLECTED_VALUE_FIELDS
        ]
    }


class MongoRepository:
    def __init__(self, database: Any, collection_name: str) -> None:
        self.database = database
        self.collection = database[collection_name]

    async def find_by_application_id(
        self, id_field: str, application_id: str
    ) -> dict[str, Any] | None:
        result = self.collection.find_one({id_field: application_id})
        return await result if hasattr(result, "__await__") else result

    async def insert(self, document: dict[str, Any]) -> dict[str, Any]:
        result = self.collection.insert_one(document)
        if hasattr(result, "__await__"):
            result = await result
        document["_id"] = result.inserted_id
        return document

    async def delete_by_application_id(
        self, id_field: str, application_id: str
    ) -> bool:
        result = self.collection.delete_one({id_field: application_id})
        if hasattr(result, "__await__"):
            result = await result
        return bool(result.deleted_count)


class ConversationRepository(MongoRepository):
    def __init__(self, database: Any) -> None:
        super().__init__(database, "conversations")

    async def get_collected_values(
        self, conversation_id: str
    ) -> dict[str, Any]:
        conversation = await self.find_by_application_id(
            "conversation_id", conversation_id
        )
        if conversation is None:
            return {}

        collected_values = conversation.get("collected_values", {})
        if not isinstance(collected_values, dict):
            raise TypeError("Conversation collected_values must be an object.")
        return dict(collected_values)

    async def get_covid_symptom_screening(
        self, conversation_id: str
    ) -> dict[str, Any] | None:
        conversation = await self.find_by_application_id(
            "conversation_id", conversation_id
        )
        if conversation is None:
            return None
        screening = conversation.get("covid_symptom_screening")
        if screening is None:
            return None
        if not isinstance(screening, dict):
            raise TypeError("COVID symptom screening state must be an object.")
        return dict(screening)

    async def set_covid_symptom_screening(
        self, conversation_id: str, screening: dict[str, Any]
    ) -> None:
        result = self.collection.update_one(
            {"conversation_id": conversation_id},
            {
                "$set": {
                    "covid_symptom_screening": screening,
                    "updated_at": datetime.now(timezone.utc),
                }
            },
        )
        if hasattr(result, "__await__"):
            result = await result
        if not result.matched_count:
            raise LookupError(f"Conversation not found: {conversation_id}")

    async def merge_collected_values(
        self, conversation_id: str, fields: dict[str, Any]
    ) -> dict[str, Any]:
        invalid_fields = set(fields) - set(COLLECTED_VALUE_FIELDS)
        if invalid_fields:
            raise ValueError(
                "Unsupported collected value fields: "
                f"{', '.join(sorted(invalid_fields))}"
            )
        if not fields:
            return await self.get_collected_values(conversation_id)

        value_updates = {
            f"collected_values.{name}": {"$literal": value}
            for name, value in fields.items()
        }
        update_pipeline = [
            {
                "$set": {
                    **value_updates,
                    "updated_at": datetime.now(timezone.utc),
                }
            },
            {
                "$set": {
                    "collected_values.confirmation_status": {
                        "$cond": [
                            _all_collected_values_present(),
                            "awaiting_confirmation",
                            "collecting",
                        ]
                    }
                }
            },
        ]
        result = self.collection.find_one_and_update(
            {"conversation_id": conversation_id},
            update_pipeline,
            return_document=ReturnDocument.AFTER,
        )
        if hasattr(result, "__await__"):
            result = await result
        if result is None:
            raise LookupError(f"Conversation not found: {conversation_id}")

        collected_values = result.get("collected_values", {})
        if not isinstance(collected_values, dict):
            raise TypeError("Conversation collected_values must be an object.")
        return dict(collected_values)

    async def confirm_collected_values(self, conversation_id: str) -> bool:
        result = self.collection.update_one(
            {
                "conversation_id": conversation_id,
                "collected_values.confirmation_status": "awaiting_confirmation",
            },
            {
                "$set": {
                    "collected_values.confirmation_status": "confirmed",
                    "updated_at": datetime.now(timezone.utc),
                }
            },
        )
        if hasattr(result, "__await__"):
            result = await result
        return bool(result.matched_count)

    async def reset_confirmation(self, conversation_id: str) -> bool:
        result = self.collection.update_one(
            {"conversation_id": conversation_id},
            [
                {
                    "$set": {
                        "collected_values.confirmation_status": {
                            "$cond": [
                                _all_collected_values_present(),
                                "awaiting_confirmation",
                                "collecting",
                            ]
                        },
                        "updated_at": datetime.now(timezone.utc),
                    }
                }
            ],
        )
        if hasattr(result, "__await__"):
            result = await result
        return bool(result.matched_count)

    async def touch(self, conversation_id: str, updated_at: Any) -> None:
        result = self.collection.update_one(
            {"conversation_id": conversation_id},
            {"$set": {"updated_at": updated_at}},
        )
        if hasattr(result, "__await__"):
            await result

    async def list_all(self) -> list[dict[str, Any]]:
        cursor = self.collection.find({}).sort("updated_at", -1)
        result = cursor.to_list(length=None)
        if hasattr(result, "__await__"):
            return await result
        return list(result)


class MessageRepository(MongoRepository):
    def __init__(self, database: Any) -> None:
        super().__init__(database, "messages")

    async def list_for_conversation(
        self, conversation_id: str
    ) -> list[dict[str, Any]]:
        cursor = self.collection.find(
            {"conversation_id": conversation_id}
        ).sort("created_at", 1)
        result = cursor.to_list(length=None)
        if hasattr(result, "__await__"):
            return await result
        return list(result)

    async def delete_for_conversation(self, conversation_id: str) -> int:
        result = self.collection.delete_many({"conversation_id": conversation_id})
        if hasattr(result, "__await__"):
            result = await result
        return int(result.deleted_count)


class PredictionRepository(MongoRepository):
    def __init__(self, database: Any) -> None:
        super().__init__(database, "predictions")

    async def save_follow_up(
        self, prediction_id: str, follow_up: dict[str, Any]
    ) -> None:
        result = self.collection.update_one(
            {"prediction_id": prediction_id}, {"$set": {"follow_up": follow_up}}
        )
        if hasattr(result, "__await__"):
            await result

    async def list_for_conversation(
        self, conversation_id: str
    ) -> list[dict[str, Any]]:
        cursor = self.collection.find(
            {"conversation_id": conversation_id}
        ).sort("created_at", -1)
        result = cursor.to_list(length=None)
        if hasattr(result, "__await__"):
            return await result
        return list(result)

    async def delete_for_conversation(self, conversation_id: str) -> int:
        result = self.collection.delete_many({"conversation_id": conversation_id})
        if hasattr(result, "__await__"):
            result = await result
        return int(result.deleted_count)


class UploadRepository(MongoRepository):
    """File details shared by the X-ray and test-report collections."""

    async def delete_for_conversation(self, conversation_id: str) -> int:
        result = self.collection.delete_many({"conversation_id": conversation_id})
        if hasattr(result, "__await__"):
            result = await result
        return int(result.deleted_count)


class UploadedCovidXrayRepository(UploadRepository):
    def __init__(self, database: Any) -> None:
        super().__init__(database, "uploaded_covid_xrays")


class UploadedTestReportRepository(UploadRepository):
    def __init__(self, database: Any) -> None:
        super().__init__(database, "uploaded_test_reports")

    async def list_for_conversation(
        self, conversation_id: str
    ) -> list[dict[str, Any]]:
        cursor = self.collection.find(
            {"conversation_id": conversation_id}
        ).sort("created_at", 1)
        result = cursor.to_list(length=None)
        if hasattr(result, "__await__"):
            return await result
        return list(result)


MongoDBRepository = MongoRepository
