"""MongoDB collection validators and indexes, as defined in DB-Structure.md.

Validators enforce types, required fields and enumerations. Limits that
belong to the API contract (accepted MIME types, maximum upload size,
message length) are deliberately not duplicated here (DB-Structure.md §7).
"""

from typing import Any

from backend.shared.preprocessing.text_preprocessing import TEXT_FEATURE_NAMES

NON_EMPTY_STRING: dict[str, Any] = {"bsonType": "string", "minLength": 1}
OPTIONAL_STRING: dict[str, Any] = {"bsonType": ["string", "null"]}
UTC_DATE: dict[str, Any] = {"bsonType": "date"}
COLLECTED_VALUE_FIELDS = tuple(TEXT_FEATURE_NAMES)
COLLECTED_VALUE_NUMBER: dict[str, Any] = {
    "bsonType": ["double", "int", "long", "null"]
}
COLLECTED_VALUE_SEX: dict[str, Any] = {
    "bsonType": ["string", "int", "long", "double", "null"]
}
COVID_SYMPTOM_FIELDS = (
    "cough",
    "fever",
    "sore_throat",
    "shortness_of_breath",
    "head_ache",
    "age_60_and_above",
    "gender",
    "abroad",
    "contact_with_covid_positive_patient",
)


def _validator(required: list[str], properties: dict[str, Any]) -> dict[str, Any]:
    return {
        "$jsonSchema": {
            "bsonType": "object",
            "required": required,
            "properties": {"_id": {"bsonType": "objectId"}, **properties},
        }
    }


# X-rays and test reports store the same file details, never the file itself.
UPLOAD_VALIDATOR: dict[str, Any] = _validator(
    required=[
        "file_id",
        "filename",
        "content_type",
        "file_size",
        "storage_type",
        "created_at",
    ],
    properties={
        "file_id": NON_EMPTY_STRING,
        "conversation_id": OPTIONAL_STRING,
        "filename": NON_EMPTY_STRING,
        "content_type": NON_EMPTY_STRING,
        "file_size": {"bsonType": ["int", "long"], "minimum": 1},
        "storage_type": {"bsonType": "string", "enum": ["temporary", "gridfs"]},
        "storage_reference": OPTIONAL_STRING,
        "created_at": UTC_DATE,
    },
)

TEST_REPORT_VALIDATOR: dict[str, Any] = _validator(
    required=UPLOAD_VALIDATOR["$jsonSchema"]["required"],
    properties={
        **UPLOAD_VALIDATOR["$jsonSchema"]["properties"],
        "extracted_text": OPTIONAL_STRING,
    },
)


COLLECTION_VALIDATORS: dict[str, dict[str, Any]] = {
    "conversations": _validator(
        required=["conversation_id", "created_at", "updated_at"],
        properties={
            "conversation_id": NON_EMPTY_STRING,
            "title": OPTIONAL_STRING,
            "session_ref": OPTIONAL_STRING,
            "collected_values": {
                "bsonType": "object",
                "properties": {
                    **{
                        name: (
                            COLLECTED_VALUE_SEX
                            if name == "sex"
                            else COLLECTED_VALUE_NUMBER
                        )
                        for name in COLLECTED_VALUE_FIELDS
                    },
                    "confirmation_status": {"bsonType": "string"},
                },
            },
            "covid_symptom_screening": {
                "bsonType": "object",
                "required": ["status", "step", "answers"],
                "properties": {
                    "status": {
                        "bsonType": "string",
                        "enum": ["in_progress", "completed", "cancelled"],
                    },
                    "step": {
                        "bsonType": ["int", "long"],
                        "minimum": 0,
                        "maximum": len(COVID_SYMPTOM_FIELDS),
                    },
                    "answers": {
                        "bsonType": "object",
                        "properties": {
                            name: {"bsonType": ["int", "long"], "enum": [0, 1]}
                            for name in COVID_SYMPTOM_FIELDS
                        },
                    },
                },
            },
            "created_at": UTC_DATE,
            "updated_at": UTC_DATE,
        },
    ),
    "messages": _validator(
        required=[
            "message_id",
            "conversation_id",
            "role",
            "content",
            "message_type",
            "created_at",
        ],
        properties={
            "message_id": NON_EMPTY_STRING,
            "conversation_id": NON_EMPTY_STRING,
            "role": {"bsonType": "string", "enum": ["user", "assistant"]},
            "content": {"bsonType": "string"},
            "message_type": {
                "bsonType": "string",
                "enum": ["text", "prediction", "guidance"],
            },
            "prediction_id": OPTIONAL_STRING,
            "created_at": UTC_DATE,
        },
    ),
    "predictions": _validator(
        required=["prediction_id", "input_type", "model_name", "prediction", "created_at"],
        properties={
            "prediction_id": NON_EMPTY_STRING,
            "conversation_id": OPTIONAL_STRING,
            "message_id": OPTIONAL_STRING,
            "input_type": {
                "bsonType": "string",
                "enum": ["image", "text", "symptom"],
            },
            "model_name": NON_EMPTY_STRING,
            "model_version": OPTIONAL_STRING,
            "input_reference": OPTIONAL_STRING,
            "prediction": NON_EMPTY_STRING,
            "confidence": {
                "bsonType": ["double", "int", "long", "decimal", "null"],
                "minimum": 0,
                "maximum": 1,
            },
            "guidance": OPTIONAL_STRING,
            "follow_up": {"bsonType": ["object", "null"]},
            "created_at": UTC_DATE,
        },
    ),
    "uploaded_covid_xrays": UPLOAD_VALIDATOR,
    "uploaded_test_reports": TEST_REPORT_VALIDATOR,
}


COLLECTION_INDEXES: dict[str, list[dict[str, Any]]] = {
    "conversations": [
        {"keys": [("conversation_id", 1)], "name": "uq_conversation_id", "unique": True},
        {"keys": [("updated_at", -1)], "name": "ix_conversation_updated_at"},
    ],
    "messages": [
        {"keys": [("message_id", 1)], "name": "uq_message_id", "unique": True},
        {
            "keys": [("conversation_id", 1), ("created_at", 1)],
            "name": "ix_messages_conversation_created",
        },
    ],
    "predictions": [
        {"keys": [("prediction_id", 1)], "name": "uq_prediction_id", "unique": True},
        {
            "keys": [("conversation_id", 1), ("created_at", -1)],
            "name": "ix_predictions_conversation_created",
        },
    ],
    "uploaded_covid_xrays": [
        {"keys": [("file_id", 1)], "name": "uq_file_id", "unique": True},
        # Index name predates the collection rename; MongoDB keeps it on rename.
        {"keys": [("conversation_id", 1)], "name": "ix_uploaded_files_conversation"},
    ],
    "uploaded_test_reports": [
        {"keys": [("file_id", 1)], "name": "uq_file_id", "unique": True},
        {
            "keys": [("conversation_id", 1)],
            "name": "ix_uploaded_test_reports_conversation",
        },
    ],
}
