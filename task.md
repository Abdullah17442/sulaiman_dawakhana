# COVID-19 AI Chatbot — Low-Level Architecture

## 1. Confirmed Technology Stack

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | Next.js | Web application and chatbot UI |
| Backend | Python + FastAPI | API handling and business logic |
| Database | MongoDB | Conversations, messages, predictions, and uploaded-file metadata |
| AI Integration | Gemini API | Chatbot conversations and follow-up questions |
| ML Model 1 | COVID-19 Image-Based Model | Image classification |
| ML Model 2 | COVID-19 Text-Based Model | Text-based classification |

**Architecture decision:** Keep both trained models inside the Python/FastAPI backend as independent inference modules. Next.js communicates with FastAPI through REST APIs. FastAPI communicates with MongoDB and Gemini.

## 2. Low-Level Architecture Diagram — PlantUML

```plantuml
@startuml
title COVID-19 AI Chatbot - Low-Level System Architecture

left to right direction

skinparam backgroundColor white
skinparam shadowing false
skinparam componentStyle rectangle
skinparam packageStyle rectangle
skinparam linetype ortho
skinparam nodesep 40
skinparam ranksep 55
skinparam defaultFontName Arial
skinparam defaultFontSize 13

skinparam package {
    FontStyle bold
    BorderColor #475569
}
skinparam component {
    BackgroundColor white
    BorderColor #64748B
    FontColor #1E293B
}
skinparam database {
    BackgroundColor #F3E8FF
    BorderColor #8B5CF6
}

actor User

package "Frontend Layer - Next.js" #FFF8E1 {
    component "Web Pages\\n(Home / Chat)" as Pages
    component "Chat UI\\n(Message Input / History)" as ChatUI
    component "Image Upload\\n(File Validation)" as Upload
    component "Results UI\\n(Prediction / Guidance)" as Results
    component "API Client\\n(HTTP Requests)" as Client

    Pages --> ChatUI
    ChatUI --> Client
    Upload --> Client
    Client --> Results
}

package "Backend Layer - FastAPI" #EAF3FF {
    component "REST API Router\\n(Endpoints)" as API
    component "Request Controller" as Controller
    component "AI Model Router" as Router
    component "Chat Service\\n(Conversation Handling)" as ChatService
    component "Prediction Service\\n(Result Processing)" as PredictionService
    component "Gemini Client\\n(API Integration)" as GeminiClient
    component "Database Repository\\n(CRUD Operations)" as Repository

    API --> Controller
    Controller --> Router
    Controller --> ChatService
    Router --> PredictionService
    ChatService --> GeminiClient
    Controller --> Repository
    ChatService --> Repository
    PredictionService --> Repository
}

package "Machine Learning Layer - Python" #ECFDF0 {
    component "Image Preprocessing\\n(Resize / Normalize)" as ImagePrep
    component "COVID-19 Image-Based\\nModel" as ImageModel
    component "Text Preprocessing\\n(Cleaning / Tokenization)" as TextPrep
    component "COVID-19 Text-Based\\nModel" as TextModel

    ImagePrep --> ImageModel
    TextPrep --> TextModel
}

database "MongoDB\\n\\nConversations\\nMessages\\nPredictions\\nUploaded File Metadata" as DB

cloud "External Service" {
    component "Google Gemini API\\n(Conversational AI)" as Gemini
}

User --> Pages
Client --> API : HTTPS / REST
Router --> ImagePrep : Image Input
Router --> TextPrep : Text Input
ImageModel --> PredictionService : Prediction + Guidance
TextModel --> PredictionService : Prediction + Guidance
GeminiClient --> Gemini : Prompt + Context
Gemini --> GeminiClient : Generated Response
Repository <--> DB
ChatService --> Controller : Chat Response
PredictionService --> Controller : Prediction Result
Controller --> API : JSON Response
@enduml
```

## 3. Detailed Module Responsibilities

| Module | Responsibility |
|---|---|
| Web Pages | Main application pages and navigation; no login or registration screens. |
| Chat UI | Display messages and accept follow-up questions. |
| Image Upload | Accept and validate medical images. |
| Results UI | Display predictions and guidance. |
| API Client | Send requests to FastAPI. |
| REST API Router | Expose backend endpoints. |
| Request Controller | Coordinate application workflows. |
| AI Model Router | Select the image-based or text-based model. |
| Prediction Service | Process model results and guidance. |
| Chat Service | Manage ongoing conversations and follow-up questions. |
| Gemini Client | Communicate with Gemini API. |
| Database Repository | Read and write MongoDB records. |
| Preprocessing Modules | Prepare inputs for trained models. |

## 4. Backend API Endpoints

These are internal FastAPI endpoints, not separate external API subscriptions. Authentication, registration, and login endpoints are excluded.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/predict/image` | Submit an image for COVID-19 prediction. |
| POST | `/api/v1/predict/text` | Submit text for COVID-19 prediction. |
| POST | `/api/v1/chat/message` | Send a chatbot message or follow-up question. |
| GET | `/api/v1/chat/history` | Retrieve conversation history. |
| GET | `/api/v1/chat/{id}` | Retrieve a specific conversation. |
| DELETE | `/api/v1/chat/{id}` | Delete a conversation. |
| GET | `/api/v1/health` | Check backend availability. |

**Image upload:** Use multipart form data and validate file type and size before inference.

## 5. MongoDB Database Structure

Use one MongoDB database with multiple collections. Since login and user accounts are out of scope, the core design does not require a users collection or user credentials.

| Collection | Stored information |
|---|---|
| `conversations` | Conversation ID, creation date, and optional session/client reference. |
| `messages` | User messages, chatbot responses, role/type, and timestamps. |
| `predictions` | Model type, prediction, confidence score (if provided), guidance, and timestamp. |
| `uploaded_covid_xrays` | File metadata and storage reference for uploaded X-rays. |
| `uploaded_test_reports` | File metadata and extracted text of uploaded test reports. The file is not stored. |

**Image storage:** Images can be processed temporarily and discarded, with only prediction metadata retained. If persistent image storage is required, MongoDB GridFS is an option.

## 6. External APIs and Services

### Google Gemini API — Required external AI API

- Understand user follow-up questions.
- Use relevant conversation and prediction context.
- Generate conversational explanations.
- Integration: Python SDK `google-genai`.
- Store the API key in backend environment variables; never expose it in Next.js browser code.
- Documentation: <https://ai.google.dev/gemini-api/docs>

### MongoDB — Required database service, not an AI API

- Store conversations, messages, predictions, and optional uploaded-file metadata.
- Integration: PyMongo.
- Documentation: <https://www.mongodb.com/docs/languages/python/pymongo-driver/current/>

**Other external APIs:** None are required for the stated scope. OAuth, email, SMS, medical-data APIs, and third-party image storage are optional only if the scope later adds those capabilities.

## 7. Complete System Workflow

1. **User opens the Next.js web application:** The user opens the chatbot directly; no login is required.
2. **User submits input:** The user uploads a medical image or enters COVID-19-related text.
3. **FastAPI receives the request:** The API validates the request and forwards it to the appropriate processing module.
4. **AI Model Router selects a model:**
   - Image input → image preprocessing → COVID-19 image model.
   - Text input → text preprocessing → COVID-19 text model.
5. **Model returns prediction and guidance:** The Prediction Service receives the model output and prepares the result for display.
6. **Gemini handles conversation:** Gemini receives the user's question and relevant conversation/prediction context. It supports follow-up questions without overriding the trained model's result.
7. **MongoDB stores records:** Messages, conversation context, prediction records, and relevant file metadata are stored in the same database.
8. **Next.js displays the response:** The user sees the prediction, guidance, and chatbot response.

## 8. Recommended Project Structure

```text
covid-ai-chatbot/
├── frontend/                         # Next.js
│   ├── app/                           # Pages and layouts
│   ├── components/                    # Chat, upload, results
│   ├── services/                      # FastAPI client
│   ├── hooks/                         # Chat and upload logic
│   └── types/                         # TypeScript interfaces
│
├── backend/                          # FastAPI
│   ├── main.py                        # Application entry point
│   ├── chat.py                        # Chat REST endpoints
│   ├── covid_symptom_screening.py    # Screening REST endpoints
│   ├── documents.py                   # Document REST endpoints
│   ├── errors.py                      # API error handling
│   ├── health.py                      # Health endpoint
│   ├── predict.py                     # Prediction REST endpoints
│   ├── controllers/                   # Request handling
│   ├── services/                      # Business logic
│   ├── models/                        # Model loading and inference
│   ├── preprocessing/                 # Image and text processing
│   ├── gemini/                        # Gemini API integration
│   ├── database/                      # MongoDB connection/repositories
│   ├── schemas/                       # Pydantic schemas
│   ├── config/                        # Environment configuration
│   └── .env                           # Backend secrets/configuration
│
├── trained_models/
│   ├── covid_image_model/             # Image model weights
│   └── covid_text_model/              # Text model weights
```

## 9. Important Implementation Considerations

1. Keep the Gemini API key in FastAPI; never expose it in Next.js client-side code.
2. Keep the image and text models independent so either model can be updated without affecting the other.
3. Store conversation context so Gemini can answer follow-up questions.
4. Validate uploaded image formats and file sizes before inference.
5. Because authentication is out of scope, do not implement registration, login, password handling, JWT authentication, or protected account routes. Consider basic abuse protection and rate limiting before public deployment.
6. Medical predictions must be presented as decision support, not confirmed diagnoses. Ensure guidance is clinically reviewed and do not let Gemini invent medical conclusions.

## 10. Recommended Implementation Order

1. Set up MongoDB and the FastAPI application.
2. Integrate both trained models.
3. Build image and text prediction endpoints.
4. Integrate Gemini and conversation context.
5. Develop the Next.js chatbot UI.
6. Connect frontend and backend.
7. Test model, chat, persistence, validation, and safety flows.
8. Deploy and monitor the application.
