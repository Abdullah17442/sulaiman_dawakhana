# Project Structure

This is the source-controlled project layout. Local/generated directories such as
`.git/`, `.venv/`, `.venv-adk/`, `node_modules/`, `.next/`, `.pytest_cache/`,
`__pycache__/`, and compiled Python cache files are omitted.

```text
Sulaiman_DawaKhana/
├── .gitignore
├── .vscode/
│   └── settings.json
├── API-Contract.md
├── Agent.md
├── DB-Structure.md
├── Signals.md
├── laws.md
├── requirements.txt
├── roles.md
├── structure.md
├── task.md
├── trained_model.md
├── backend/
│   ├── README.md
│   ├── __init__.py
│   ├── main.py
│   ├── test_api_skeleton.py
│   ├── test_database_setup.py
│   ├── test_main.py
│   ├── test_phase2_prediction.py
│   ├── chat.py
│   ├── covid_symptom_screening.py
│   ├── documents.py
│   ├── errors.py
│   ├── health.py
│   ├── predict.py
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py
│   ├── controllers/
│   │   ├── __init__.py
│   │   ├── chat_controller.py
│   │   └── prediction_controller.py
│   ├── database/
│   │   ├── __init__.py
│   │   ├── repositories.py
│   │   ├── schema.py
│   │   └── setup.py
│   ├── gemini/
│   │   └── __init__.py
│   ├── migrations/
│   │   ├── audit/
│   │   ├── cases/
│   │   ├── context/
│   │   ├── imaging/
│   │   ├── platform/
│   │   └── reports/
│   ├── models/
│   │   ├── __init__.py
│   │   ├── image_model.py
│   │   ├── model_router.py
│   │   └── text_model.py
│   ├── preprocessing/
│   │   ├── __init__.py
│   │   ├── image_preprocessing.py
│   │   └── text_preprocessing.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── chat.py
│   │   ├── common.py
│   │   └── prediction.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── chat_service.py
│   │   └── prediction_service.py
│   ├── src/
│   │   └── generaldoctor/
│   ├── src/generaldoctor_backend.egg-info/
│   │   ├── PKG-INFO
│   │   ├── SOURCES.txt
│   │   ├── dependency_links.txt
│   │   ├── requires.txt
│   │   └── top_level.txt
│   └── tests/
│       ├── architecture/
│       ├── audit/
│       ├── cases/
│       ├── context/
│       ├── emergency/
│       ├── explanation/
│       ├── imaging/
│       ├── knowledge/
│       ├── migrations/
│       ├── models/
│       ├── orchestration/
│       ├── packaging/
│       ├── platform/
│       ├── reports/
│       └── summary/
├── frontend/
│   ├── AGENTS.md
│   ├── README.md
│   ├── .env.example
│   ├── deployment-env.test.ts
│   ├── deployment-env.ts
│   ├── eslint.config.mjs
│   ├── next-env.d.ts
│   ├── next.config.test.ts
│   ├── next.config.ts
│   ├── package.json
│   ├── package-lock.json
│   ├── tsconfig.json
│   ├── vitest.config.ts
│   ├── vitest.setup.ts
│   ├── app/
│   │   ├── globals.css
│   │   ├── layout.tsx
│   │   ├── page.tsx
│   │   └── chat/
│   │       ├── layout.tsx
│   │       ├── page.tsx
│   │       └── [id]/page.tsx
│   ├── components/
│   │   ├── chat-workspace.test.tsx
│   │   ├── chat-workspace.tsx
│   │   ├── image-upload.test.tsx
│   │   ├── image-upload.tsx
│   │   ├── message-composer.test.tsx
│   │   ├── message-composer.tsx
│   │   ├── message-list.test.tsx
│   │   ├── message-list.tsx
│   │   ├── prediction-card.tsx
│   │   ├── results-panel.test.tsx
│   │   └── results-panel.tsx
│   ├── fixtures/
│   │   └── phase0.ts
│   ├── hooks/
│   │   └── .gitkeep
│   ├── services/
│   │   ├── api-client.test.ts
│   │   ├── api-client.ts
│   │   ├── error-message.test.ts
│   │   ├── error-message.ts
│   │   ├── index.ts
│   │   ├── mock-api-client.test.ts
│   │   └── mock-api-client.ts
│   └── types/
│       └── api.ts
├── scripts/
├── trained_models/
│   ├── covid_image_model/
│   │   ├── .gitkeep
│   │   └── covid(images).pt
│   └── covid_text_model/
│       ├── .gitkeep
│       └── covid(text).joblib
```

## Root files

- `.gitignore`: Defines files and directories Git should ignore.
- `.vscode/settings.json`: Stores workspace-specific VS Code configuration.
- `API-Contract.md`: Documents API endpoints, request/response formats, and error conventions.
- `Agent.md`: Defines agent responsibilities or guidance for the project.
- `DB-Structure.md`: Describes the MongoDB collections, fields, indexes, and database design.
- `Signals.md`: Documents symptom, diagnostic, or application signal conventions.
- `laws.md`: Records legal, policy, or domain constraints that apply to the project.
- `requirements.txt`: Lists the Python dependencies for the backend and model environment.
- `roles.md`: Defines team or system roles and responsibilities.
- `structure.md`: This inventory and description of the project structure.
- `task.md`: Tracks project tasks, implementation goals, or assignment work.
- `trained_model.md`: Documents trained model information, usage, or model metadata.

## Backend

- `backend/README.md`: Setup, MongoDB, API startup, and backend test instructions.
- `backend/__init__.py`: Marks `backend` as a Python package.
- `backend/main.py`: Creates the FastAPI application, middleware, lifespan, database connection, and routes.
- `backend/test_api_skeleton.py`: Skeleton tests for API behavior.
- `backend/test_database_setup.py`: Tests database setup and initialization.
- `backend/test_main.py`: Tests the FastAPI application entry point.
- `backend/test_phase2_prediction.py`: Tests Phase 2 prediction behavior.

### Backend API modules

- `backend/chat.py`: Defines chat HTTP routes.
- `backend/covid_symptom_screening.py`: Defines COVID symptom screening routes.
- `backend/documents.py`: Defines document extraction routes.
- `backend/errors.py`: Defines custom API error handling and validation responses.
- `backend/health.py`: Defines backend health-check routes.
- `backend/predict.py`: Defines text and image prediction HTTP routes.

### Backend configuration

- `backend/config/__init__.py`: Exposes configuration helpers.
- `backend/config/settings.py`: Loads environment settings such as MongoDB configuration.

### Backend controllers

- `backend/controllers/__init__.py`: Marks the controllers package.
- `backend/controllers/chat_controller.py`: Coordinates chat requests and application logic.
- `backend/controllers/prediction_controller.py`: Coordinates prediction requests and application logic.

### Backend database

- `backend/database/__init__.py`: Marks the database package.
- `backend/database/repositories.py`: Provides MongoDB data access and repository operations.
- `backend/database/schema.py`: Defines collection structure and database fields.
- `backend/database/setup.py`: Initializes database collections and indexes.

### Backend models and preprocessing

- `backend/gemini/__init__.py`: Marks the Gemini integration package.
- `backend/models/__init__.py`: Marks the model package.
- `backend/models/image_model.py`: Loads and runs the trained image model.
- `backend/models/model_router.py`: Routes requests to the appropriate text or image model.
- `backend/models/text_model.py`: Loads and runs the trained text model.
- `backend/preprocessing/__init__.py`: Marks the preprocessing package.
- `backend/preprocessing/image_preprocessing.py`: Converts and normalizes uploaded images for inference.
- `backend/preprocessing/text_preprocessing.py`: Cleans and transforms text for model inference.

### Backend schemas and services

- `backend/schemas/__init__.py`: Marks the schemas package.
- `backend/schemas/chat.py`: Defines chat request and response data models.
- `backend/schemas/common.py`: Defines shared API data models and types.
- `backend/schemas/prediction.py`: Defines text and image prediction data models.
- `backend/services/__init__.py`: Marks the services package.
- `backend/services/chat_service.py`: Implements chat and conversation business logic.
- `backend/services/prediction_service.py`: Implements prediction workflow and result handling.

### Backend source and tests

- `backend/migrations/`: Stores migration metadata for audit, cases, context, imaging, platform, and reports.
- `backend/src/generaldoctor/`: Contains the modular GeneralDoctor backend source package.
- `backend/src/generaldoctor_backend.egg-info/`: Generated package metadata for the editable/backend Python package.
- `backend/src/generaldoctor_backend.egg-info/PKG-INFO`: Package summary and metadata.
- `backend/src/generaldoctor_backend.egg-info/SOURCES.txt`: List of files included in the package distribution.
- `backend/src/generaldoctor_backend.egg-info/dependency_links.txt`: Package dependency-link metadata.
- `backend/src/generaldoctor_backend.egg-info/requires.txt`: Package dependency requirements metadata.
- `backend/src/generaldoctor_backend.egg-info/top_level.txt`: Names the top-level import packages.
- `backend/tests/`: Contains modular pytest suites grouped by feature and architecture.

## Frontend

- `frontend/AGENTS.md`: Repository guidance for agents working on the frontend.
- `frontend/README.md`: Frontend setup, mock mode, API configuration, testing, and deployment instructions.
- `frontend/.env.example`: Example environment variables for API and mock configuration.
- `frontend/deployment-env.ts`: Validates deployment environment settings.
- `frontend/deployment-env.test.ts`: Tests deployment environment validation.
- `frontend/eslint.config.mjs`: Configures ESLint for the frontend.
- `frontend/next-env.d.ts`: Generated Next.js TypeScript declarations.
- `frontend/next.config.ts`: Configures Next.js behavior and security headers.
- `frontend/next.config.test.ts`: Tests Next.js configuration behavior.
- `frontend/package.json`: Defines scripts, dependencies, and package metadata.
- `frontend/package-lock.json`: Locks frontend dependency versions.
- `frontend/tsconfig.json`: Configures TypeScript compilation.
- `frontend/vitest.config.ts`: Configures the Vitest test runner.
- `frontend/vitest.setup.ts`: Registers frontend test environment setup.

### Frontend app

- `frontend/app/globals.css`: Defines global styles.
- `frontend/app/layout.tsx`: Defines the root Next.js layout.
- `frontend/app/page.tsx`: Implements the landing page.
- `frontend/app/chat/layout.tsx`: Defines the shared layout for chat routes.
- `frontend/app/chat/page.tsx`: Starts a new chat or presents the chat entry route.
- `frontend/app/chat/[id]/page.tsx`: Displays an existing chat by conversation ID.

### Frontend components

- `frontend/components/chat-workspace.tsx`: Renders the primary chat experience.
- `frontend/components/chat-workspace.test.tsx`: Tests the chat workspace.
- `frontend/components/image-upload.tsx`: Provides medical image selection and upload UI.
- `frontend/components/image-upload.test.tsx`: Tests image upload behavior.
- `frontend/components/message-composer.tsx`: Provides the message input and send controls.
- `frontend/components/message-composer.test.tsx`: Tests message composition.
- `frontend/components/message-list.tsx`: Renders chat messages.
- `frontend/components/message-list.test.tsx`: Tests chat message rendering.
- `frontend/components/prediction-card.tsx`: Displays a prediction summary.
- `frontend/components/results-panel.tsx`: Shows prediction and analysis results.
- `frontend/components/results-panel.test.tsx`: Tests the results panel.

### Frontend fixtures, hooks, services, and types

- `frontend/fixtures/phase0.ts`: Supplies mock API fixtures for Phase 0 UI development.
- `frontend/hooks/.gitkeep`: Preserves the hooks directory when it has no source files.
- `frontend/services/api-client.ts`: Calls the FastAPI backend over HTTP.
- `frontend/services/api-client.test.ts`: Tests the real API client.
- `frontend/services/error-message.ts`: Converts API and service failures into user-facing messages.
- `frontend/services/error-message.test.ts`: Tests error-message mapping.
- `frontend/services/index.ts`: Selects the real or mock API client.
- `frontend/services/mock-api-client.ts`: Provides an in-memory API implementation for demo mode.
- `frontend/services/mock-api-client.test.ts`: Tests mock API behavior.
- `frontend/types/api.ts`: Defines frontend API request, response, and domain types.

## Scripts and trained models

- `scripts/`: Stores project maintenance and automation scripts.
- `trained_models/covid_image_model/.gitkeep`: Keeps the image model directory in Git.
- `trained_models/covid_image_model/covid(images).pt`: Stores the trained COVID-19 PyTorch image model.
- `trained_models/covid_text_model/.gitkeep`: Keeps the text model directory in Git.
- `trained_models/covid_text_model/covid(text).joblib`: Stores the trained COVID-19 text model.
