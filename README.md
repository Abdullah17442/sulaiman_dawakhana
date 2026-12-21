# Sulaiman DawaKhana

This repository is a monorepo with separate deployment roots:

```text
backend/             FastAPI application
frontend/            Next.js application
trained_models/      Model artifacts used by the backend
requirements.txt     Backend Python dependencies
requirements-render.txt Render CPU-only PyTorch dependencies
render.yaml          Render Blueprint for the backend
```

Keep the repository root as the Render service root. The API imports the
`backend` package and reads model artifacts from `trained_models/`, so the
backend and model folders must remain in this repository layout.

## Deploy the backend to Render

Create a Render Blueprint from this repository and set `MONGODB_URI`,
`GROQ_API_KEY`, and `CORS_ORIGINS` in the Render dashboard. Include the
production Vercel origin in `CORS_ORIGINS`. Do not commit `backend/.env`.
The Blueprint installs `requirements-render.txt` (base dependencies plus
CPU-only PyTorch and XGBoost wheels) and starts `backend.main:app`.

## Deploy the frontend to Vercel

Import the same repository and set **Root Directory** to `frontend`. Use the
Next.js defaults and set these environment variables in Vercel:

- `NEXT_PUBLIC_API_BASE_URL`: the deployed Render service origin, including
  `https://` and no trailing path.
- `NEXT_PUBLIC_USE_MOCK_API`: `false`.

Do not put MongoDB or Groq credentials in Vercel; only the backend needs them.
See [frontend deployment notes](./frontend/README.md) and
[backend deployment notes](./backend/README.md) for additional setup details.
