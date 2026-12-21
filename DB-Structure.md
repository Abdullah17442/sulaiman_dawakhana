# COVID-19 AI Chatbot --- Database Structure

**Document:** `DB-Structure.md`\
**Database:** MongoDB\
**Backend integration:** Python / FastAPI using PyMongo\
**Status:** Proposed implementation baseline --- confirm pending
decisions in Section 11 before production.

------------------------------------------------------------------------

## 1. Purpose

This document defines the MongoDB database structure for the COVID-19 AI
Chatbot. It describes the collections, fields, relationships, indexes,
validation expectations, and ownership boundaries required by the
project.

The database stores:

-   Chat conversations and session metadata.
-   User and assistant messages.
-   Image-based and text-based prediction results.
-   Metadata for uploaded medical images, when retained.

The database is accessed only by the FastAPI backend. The Next.js
frontend must use the agreed REST API and must not connect directly to
MongoDB.

## 2. Confirmed scope and design decisions

  -----------------------------------------------------------------------
  Item                                Decision
  ----------------------------------- -----------------------------------
  Database engine                     MongoDB

  Database access                     FastAPI backend through PyMongo

  Core collections                    `conversations`, `messages`,
                                      `predictions`,
                                      `uploaded_covid_xrays`,
                                      `uploaded_test_reports`

  Authentication                      Excluded; no registration, login,
                                      password, or JWT collections

  Prediction types                    Image-based, text-based, and symptom-screen

  Conversational AI                   Gemini integration is handled by
                                      the backend

  Image retention                     Images may be processed temporarily
                                      and discarded; metadata collection
                                      is used when file metadata is
                                      retained

  Permanent image storage             Optional; use GridFS only if
                                      persistent image storage is
                                      approved
  -----------------------------------------------------------------------

**Recommended baseline:** Five collections. Do not create a `users`
collection or separate collections for Gemini, the image model, or the
text model under the current scope.

## 3. Database and collection inventory

Database name: `covid_ai_chatbot`

  -------------------------------------------------------------------------
                            \# Collection            Purpose
  ---------------------------- --------------------- ----------------------
                             1 `conversations`       One record per chatbot
                                                     conversation/session

                             2 `messages`            User messages and
                                                     assistant responses

                             3 `predictions`         Results returned by
                                                     the trained image and
                                                     text models

                             4 `uploaded_covid_xrays` Metadata and optional
                                                     storage references for
                                                     uploaded X-ray images

                             5 `uploaded_test_reports` Metadata for uploaded
                                                     test reports
  -------------------------------------------------------------------------

## 4. Collection definitions

### 4.1 `conversations`

**Purpose:** Stores the identity and lifecycle metadata of each chatbot
conversation, including saved progress for the optional COVID symptom screen.

  ---------------------------------------------------------------------------
  Field               BSON type                     Required Description
  ------------------- ---------------- --------------------- ----------------
  `_id`               ObjectId                           Yes MongoDB primary
                                                             identifier

  `conversation_id`   String                             Yes Public
                                                             application
                                                             identifier;
                                                             unique

  `title`             String                              No Optional
                                                             conversation
                                                             title

  `session_ref`       String                              No Anonymous
                                                             session
                                                             reference, if
                                                             the application
                                                             uses one

  `created_at`        Date                               Yes UTC creation
                                                             timestamp

  `updated_at`        Date                               Yes UTC timestamp of
                                                             the latest
                                                             activity

  `covid_symptom_screening` Object                      No Screen status,
                                                             question index,
                                                             and binary answers
  ---------------------------------------------------------------------------

Example document:

``` json
{
  "_id": { "$oid": "675000000000000000000001" },
  "conversation_id": "conv_01JEXAMPLE",
  "title": "COVID-19 Image Analysis",
  "session_ref": "session_01JEXAMPLE",
  "created_at": { "$date": "2026-12-10T10:00:00Z" },
  "updated_at": { "$date": "2026-12-10T10:15:00Z" }
}
```

Implementation notes:

-   Generate `conversation_id` on the backend, preferably as a
    UUID/UUIDv7 or another collision-resistant identifier.
-   Update `updated_at` whenever a message or prediction is added.
-   A conversation ID is an identifier, **not proof of ownership or
    authorization**. Since authentication is excluded, define an
    anonymous session mechanism and access policy before deployment.

### 4.2 `messages`

**Purpose:** Stores the chronological messages exchanged in a
conversation, including user input, assistant replies, and
prediction/guidance messages presented in the chat.

  --------------------------------------------------------------------------------------------
  Field               BSON type                     Required Description
  ------------------- ---------------- --------------------- ---------------------------------
  `_id`               ObjectId                           Yes MongoDB primary identifier

  `message_id`        String                             Yes Unique application-level message
                                                             identifier

  `conversation_id`   String                             Yes References
                                                             `conversations.conversation_id`

  `role`              String                             Yes `user` or `assistant`

  `content`           String                             Yes Message text

  `message_type`      String                             Yes `text`, `prediction`, or
                                                             `guidance`

  `prediction_id`     String / null                       No Related prediction identifier,
                                                             when applicable

  `created_at`        Date                               Yes UTC message timestamp
  --------------------------------------------------------------------------------------------

Example document:

``` json
{
  "_id": { "$oid": "675000000000000000000002" },
  "message_id": "msg_01JEXAMPLE",
  "conversation_id": "conv_01JEXAMPLE",
  "role": "assistant",
  "content": "The model returned the following result. This output is decision support, not a confirmed diagnosis.",
  "message_type": "prediction",
  "prediction_id": "pred_01JEXAMPLE",
  "created_at": { "$date": "2026-12-10T10:05:00Z" }
}
```

Implementation notes:

-   Store both user and assistant messages.
-   Preserve chronological ordering using `created_at`.
-   Use `prediction_id` to link a displayed prediction message to its
    prediction record.
-   Do not store unnecessary sensitive health information in message
    content.
-   Define message length limits at the API/schema layer.

### 4.3 `predictions`

**Purpose:** Stores the actual outputs produced by the trained COVID-19
image-based and text-based models.

All model types use this collection. The `input_type` and `model_name`
fields identify which model generated each result.

  -------------------------------------------------------------------------------------
  Field               BSON type                     Required Description
  ------------------- ---------------- --------------------- --------------------------
  `_id`               ObjectId                           Yes MongoDB primary identifier

  `prediction_id`     String                             Yes Unique application-level
                                                             prediction identifier

  `conversation_id`   String / null                       No Associated conversation,
                                                             if prediction is part of a
                                                             chat

  `message_id`        String / null                       No Related message, if
                                                             applicable

  `input_type`        String                             Yes `image`, `text`,
                                                             or `symptom`

  `model_name`        String                             Yes Model identifier,
                                                             e.g. `covid_image_model`,
                                                             `covid_text_model`,
                                                             or `covid_symptom_model`

  `model_version`     String / null                       No Version of the model used

  `input_reference`   String / null                       No Related
                                                             `uploaded_covid_xrays.file_id`
                                                             for image input, or
                                                             another safe reference

  `prediction`        String                             Yes Exact class/result
                                                             returned by the trained
                                                             model

  `confidence`        Number / null                       No Confidence value if the
                                                             model returns one

  `guidance`          String / null                       No Clinically reviewed
                                                             guidance associated with
                                                             the result

  `created_at`        Date                               Yes UTC prediction timestamp
  -------------------------------------------------------------------------------------

Example document:

``` json
{
  "_id": { "$oid": "675000000000000000000003" },
  "prediction_id": "pred_01JEXAMPLE",
  "conversation_id": "conv_01JEXAMPLE",
  "message_id": "msg_01JEXAMPLE",
  "input_type": "image",
  "model_name": "covid_image_model",
  "model_version": "1.0",
  "input_reference": "file_01JEXAMPLE",
  "prediction": "MODEL_RETURNED_CLASS",
  "confidence": 0.94,
  "guidance": "Follow the clinically approved guidance for this result and consult a qualified healthcare professional.",
  "created_at": { "$date": "2026-12-10T10:05:00Z" }
}
```

Implementation notes:

-   `input_type` must be restricted to `image`, `text`, or `symptom`.
-   `confidence` is optional. Do not fabricate a confidence value when
    the model does not return one.
-   If confidence is stored as a fraction, document the range as `0.0`
    to `1.0` and validate it accordingly.
-   `prediction` must preserve the trained model's output. Gemini may
    explain the result but must not replace, alter, or independently
    determine the model prediction.
-   Guidance must come from an approved/clinically reviewed source or
    rule set. Gemini-generated text must not be presented as a clinical
    diagnosis or as a replacement for approved guidance.
-   `follow_up` (Object / null, optional) holds the user's answers when a
    COVID result has a confidence above 0.50 and below 0.70: `asked`, the
    ID of the question awaiting an answer, and `answers`, a map of question
    ID to `yes`, `no` or `unsure`. It never changes `prediction` or
    `confidence`.
-   Avoid storing raw text or medical image contents in this collection.
    Store only the minimum reference and result data required.

### 4.4 `uploaded_covid_xrays`

Formerly `uploaded_files`; the backend renames the old collection at startup.

**Purpose:** Stores metadata for uploaded medical images when the
application needs to retain a record of the upload. The actual image may
be processed temporarily and discarded.

  ---------------------------------------------------------------------------------
  Field                 BSON type                     Required Description
  --------------------- ---------------- --------------------- --------------------
  `_id`                 ObjectId                           Yes MongoDB primary
                                                               identifier

  `file_id`             String                             Yes Unique
                                                               application-level
                                                               file identifier

  `conversation_id`     String / null                       No Associated
                                                               conversation, if
                                                               applicable

  `filename`            String                             Yes Sanitized/original
                                                               display filename

  `content_type`        String                             Yes Validated MIME type,
                                                               e.g. `image/jpeg`

  `file_size`           Number                             Yes File size in bytes

  `storage_type`        String                             Yes `temporary` or
                                                               `gridfs`

  `storage_reference`   String / null                       No Storage key/GridFS
                                                               ID when applicable

  `created_at`          Date                               Yes UTC upload timestamp
  ---------------------------------------------------------------------------------

Example document for temporary processing:

``` json
{
  "_id": { "$oid": "675000000000000000000004" },
  "file_id": "file_01JEXAMPLE",
  "conversation_id": "conv_01JEXAMPLE",
  "filename": "medical_scan.jpg",
  "content_type": "image/jpeg",
  "file_size": 204800,
  "storage_type": "temporary",
  "storage_reference": null,
  "created_at": { "$date": "2026-12-10T10:02:00Z" }
}
```

Implementation notes:

-   Validate file extension, MIME type, actual file content, and size
    before inference.
-   Never trust a client-supplied filename or MIME type without backend
    validation.
-   Do not persist image bytes in this collection.
-   If persistent image retention is approved, store the image in GridFS
    and save its GridFS file ID in `storage_reference`; use
    `storage_type: "gridfs"`.
-   If images are processed and discarded without any need for upload
    history, this collection can remain unused or be omitted from the
    deployed database. The design includes it for
    optional metadata retention.

### 4.5 `uploaded_test_reports`

**Purpose:** Records each test report read through
`POST /api/v1/documents/extract`. It has the same fields, validation and
indexes as `uploaded_covid_xrays` (section 4.4), plus `extracted_text`.

-   `file_id` is the `document_id` returned by the API.
-   `extracted_text` (String / null, optional) holds the text read from the
    report. The report file itself is not stored.
-   **Privacy decision (2026-12-17):** the text is stored so the assistant can
    use it. It is medical data: it is also shown as a chat message, and it is
    sent to Gemini with each question in that conversation.
-   Records are deleted together with their conversation.

## 5. Relationships

MongoDB does not enforce relational foreign keys. The application
maintains references using the application-level IDs below.

``` text
conversations
  ├── conversation_id
  │     ├── messages.conversation_id
  │     ├── predictions.conversation_id
  │     ├── uploaded_covid_xrays.conversation_id
  │     └── uploaded_test_reports.conversation_id
  │
  ├── messages.message_id
  │     └── predictions.message_id (optional reference)
  │
  ├── predictions.prediction_id
  │     └── messages.prediction_id (optional reference)
  │
  └── uploaded_covid_xrays.file_id
        └── predictions.input_reference (optional reference)
```

  ---------------------------------------------------------------------------
  Parent             Child              Relationship      Join/reference
                                                          field
  ------------------ ------------------ ----------------- -------------------
  `conversations`    `messages`         One-to-many       `conversation_id`

  `conversations`    `predictions`      One-to-many       `conversation_id`

  `conversations`    `uploaded_covid_xrays`   One-to-many,      `conversation_id`
                                        optional          

  `predictions`      `messages`         One-to-many or    `prediction_id`
                                        linked message    

  `uploaded_covid_xrays`   `predictions`      One-to-many or    `file_id` /
                                        linked prediction `input_reference`
  ---------------------------------------------------------------------------

A prediction may exist without a conversation if the prediction endpoint
is used independently. In that case, `conversation_id` and `message_id`
may be null.

## 6. Indexes

Create indexes during backend database initialization or through a
controlled database setup/migration script.

  -------------------------------------------------------------------------------------------------
  Collection         Index                                      Type              Reason
  ------------------ ------------------------------------------ ----------------- -----------------
  `conversations`    `conversation_id`                          Unique ascending  Find a
                                                                                  conversation

  `conversations`    `updated_at`                               Descending        Sort recent
                                                                                  conversations

  `messages`         `message_id`                               Unique ascending  Identify a
                                                                                  message

  `messages`         `{ conversation_id: 1, created_at: 1 }`    Compound          Fetch
                                                                ascending         conversation
                                                                                  history in order

  `predictions`      `prediction_id`                            Unique ascending  Identify a
                                                                                  prediction

  `predictions`      `{ conversation_id: 1, created_at: -1 }`   Compound          Fetch a
                                                                                  conversation's
                                                                                  latest
                                                                                  predictions

  `uploaded_covid_xrays`   `file_id`                                  Unique ascending  Identify an
                                                                                  uploaded file

  `uploaded_covid_xrays`   `conversation_id`                          Ascending         Find files for a
                                                                                  conversation
  -------------------------------------------------------------------------------------------------

Equivalent PyMongo setup:

``` python
def create_indexes(db):
    db.conversations.create_index(
        [("conversation_id", 1)],
        unique=True,
        name="uq_conversation_id",
    )
    db.conversations.create_index(
        [("updated_at", -1)],
        name="ix_conversation_updated_at",
    )

    db.messages.create_index(
        [("message_id", 1)],
        unique=True,
        name="uq_message_id",
    )
    db.messages.create_index(
        [("conversation_id", 1), ("created_at", 1)],
        name="ix_messages_conversation_created",
    )

    db.predictions.create_index(
        [("prediction_id", 1)],
        unique=True,
        name="uq_prediction_id",
    )
    db.predictions.create_index(
        [("conversation_id", 1), ("created_at", -1)],
        name="ix_predictions_conversation_created",
    )

    db.uploaded_covid_xrays.create_index(
        [("file_id", 1)],
        unique=True,
        name="uq_file_id",
    )
    db.uploaded_covid_xrays.create_index(
        [("conversation_id", 1)],
        name="ix_uploaded_files_conversation",
    )

    db.uploaded_test_reports.create_index(
        [("file_id", 1)],
        unique=True,
        name="uq_file_id",
    )
    db.uploaded_test_reports.create_index(
        [("conversation_id", 1)],
        name="ix_uploaded_test_reports_conversation",
    )
```

If `uploaded_covid_xrays` is not used, its indexes are not required. Add
further indexes only when supported by actual query patterns.

## 7. Validation rules

Apply validation in FastAPI/Pydantic schemas and, where practical,
MongoDB collection validators.

  -----------------------------------------------------------------------
  Collection                          Validation
  ----------------------------------- -----------------------------------
  `conversations`                     `conversation_id` must be non-empty
                                      and unique; timestamps must be
                                      valid UTC dates; optional symptom
                                      screen status, step and binary answers
                                      must match the screen schema

  `messages`                          `message_id` and `conversation_id`
                                      must be non-empty; `role` must be
                                      `user` or `assistant`;
                                      `message_type` must be an allowed
                                      value

  `predictions`                       `prediction_id` must be unique;
                                      `input_type` must be `image`, `text`,
                                      or `symptom`; confidence must be null
                                      or within the documented range

  `uploaded_covid_xrays`                    `file_id` must be unique; content
                                      type must be allowed; file size
                                      must be positive and within the
                                      configured upload limit; storage
                                      type must be `temporary` or
                                      `gridfs`
  -----------------------------------------------------------------------

Recommended enumerations:

``` text
messages.role:
  - user
  - assistant

messages.message_type:
  - text
  - prediction
  - guidance

predictions.input_type:
  - image
  - text
  - symptom

uploaded_covid_xrays.storage_type:
  - temporary
  - gridfs
```

The accepted image MIME types and maximum file size must match the API
contract. Do not invent separate limits in the database layer.

## 8. Core application workflows

### 8.1 Image prediction

1.  Frontend sends an image using `POST /api/v1/predict/image` as
    multipart form data.
2.  FastAPI validates the file and processes it using the image model.
3.  If file metadata retention is enabled, FastAPI creates an
    `uploaded_covid_xrays` record.
4.  FastAPI stores the model output in `predictions`.
5.  If the request belongs to a conversation, the backend links the
    prediction to that conversation and stores the relevant message
    records.
6.  FastAPI returns the response using the approved API response
    envelope.

### 8.2 Text prediction

1.  Frontend sends text using `POST /api/v1/predict/text`.
2.  FastAPI validates and preprocesses the text.
3.  The text model generates its output.
4.  FastAPI stores the result in `predictions`.
5.  If associated with a conversation, the backend stores the relevant
    user and assistant messages.
6.  FastAPI returns the prediction response.

### 8.3 COVID symptom screen

1.  The frontend starts a screen or submits one answer at a time through
    the dedicated screening endpoints.
2.  FastAPI stores the nine binary inputs and current progress on the
    conversation document.
3.  After all answers are provided, the symptom model generates a result.
4.  FastAPI stores the result as `input_type: symptom`, without a
    confidence value, and adds an assistant prediction message.

### 8.3 Chat and follow-up questions

1.  Frontend sends a message using `POST /api/v1/chat/message`,
    including `conversation_id` when continuing an existing
    conversation.
2.  Backend creates a conversation if this is a new chat.
3.  Backend stores the user's message.
4.  Chat Service retrieves relevant conversation messages and prediction
    context.
5.  Gemini generates a conversational explanation or follow-up response.
6.  Backend stores the assistant response and updates
    `conversations.updated_at`.
7.  Backend returns the response and `conversation_id`.

Gemini's conversational output must not modify or override the stored
trained-model prediction.

### 8.4 Conversation history and deletion

-   `GET /api/v1/chat/history` retrieves history according to the agreed
    query parameters and anonymous-session access policy.
-   `GET /api/v1/chat/{id}` retrieves one conversation and its
    associated records.
-   `DELETE /api/v1/chat/{id}` deletes the conversation and its
    associated messages, predictions, and file metadata according to the
    approved retention policy.
-   If GridFS is used, delete associated GridFS objects when the
    approved deletion policy requires it.
-   Deletion must not leave orphaned records or inaccessible retained
    image data.

## 9. Data lifecycle, privacy, and safety

1.  Store only data required for the chatbot's operation.
2.  Do not store user credentials because authentication is outside the
    confirmed scope.
3.  Prefer temporary image processing and discard image bytes after
    inference unless persistent storage is explicitly approved.
4.  Restrict database network access and credentials to the backend
    service.
5.  Keep MongoDB connection strings and Gemini API keys in backend
    environment variables or a secrets manager. Never expose them in
    Next.js browser code or source control.
6.  Use TLS for database connections where supported by the deployment
    environment.
7.  Define retention and deletion periods before production deployment.
8.  Avoid logging raw medical images, full sensitive user text,
    credentials, or database connection strings.
9.  Treat model predictions as decision-support outputs, not confirmed
    medical diagnoses.
10. Ensure clinical guidance is reviewed and approved. Gemini must not
    invent medical conclusions or override the trained model.

## 10. Team ownership and implementation boundary

  Responsibility                                        Owner
  ----------------------------------------------------- ----------------
  MongoDB connection and configuration                  Team B
  Collection definitions and validators                 Team B
  Index creation and database setup                     Team B
  Repository/data-access layer                          Team B
  Conversation/message persistence                      Team B
  Prediction persistence                                Team B
  Uploaded-file metadata and optional GridFS handling   Team B
  FastAPI history and deletion endpoints                Team B
  Chat history UI and message display                   Team A
  Prediction and guidance display                       Team A
  Sending/retaining `conversation_id` in the frontend   Team A
  Consuming history and deletion APIs                   Team A
  API request/response contract                         Joint approval

Team A must use mock data/fixtures until the real FastAPI endpoints are
ready. Team A must not access MongoDB directly or import backend
database modules.

## 11. Decisions requiring joint approval

The following details should be finalized in the shared API contract and
implementation checklist before the database is treated as frozen:

-   [ ] Whether `session_ref` is required and how anonymous sessions are
    issued and validated.
-   [ ] Exact format and generation strategy for `conversation_id`,
    `message_id`, `prediction_id`, and `file_id`.
-   [ ] Whether standalone predictions create a conversation or remain
    unassociated.
-   [ ] Whether every prediction is represented by an assistant message
    or only linked when displayed in chat.
-   [ ] Whether uploaded-file metadata is retained when image bytes are
    discarded.
-   [ ] Whether persistent image storage/GridFS is required.
-   [ ] Image MIME types and maximum upload size, consistent with the
    API contract.
-   [ ] Conversation deletion behavior and any retention requirements.
-   [ ] Exact prediction labels, model version format, confidence
    semantics, and approved guidance source.
-   [ ] History pagination and sorting behavior.

## 12. Final recommendation

Implement the five-collection baseline:

1.  `conversations`
2.  `messages`
3.  `predictions`
4.  `uploaded_covid_xrays` (optional metadata collection, depending on the
    agreed upload-retention behavior)
5.  `uploaded_test_reports` (metadata and extracted text)

Keep all database operations inside Team B's FastAPI backend. Freeze
field names, ID behavior, API payloads, and deletion semantics jointly
before integration. This gives Team A a stable API contract while Team B
implements MongoDB persistence independently.

------------------------------------------------------------------------

**Document note:** This is the proposed database design derived from the
current project requirements and two-team workflow. Pending decisions in
Section 11 must be resolved before production deployment.
