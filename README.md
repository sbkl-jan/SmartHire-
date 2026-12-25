# SmartHire AI

SmartHire AI is a secure resume intelligence and job matching platform.

## Backend setup

The backend is Python 3.11+ and Flask. The initial local database is SQLite.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python run.py
```

Before running the server, replace `SECRET_KEY` and `JWT_SECRET_KEY` in `.env`.

## Backend tests

```powershell
python -m pytest
```

## Frontend setup

The React frontend uses Vite, Tailwind CSS, Axios, React Router, and Vitest.

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

The frontend runs at `http://127.0.0.1:5173`. The backend must run at
`http://127.0.0.1:5000`.

## Frontend tests and build

```powershell
cd frontend
npm test
npm run build
```

## Resume extraction API

Authenticated users can upload PDF or DOCX files:

```text
POST /api/resumes/upload
GET /api/resumes
DELETE /api/resumes/:id
```

Uploads are limited to 5 MB. The backend validates extensions, MIME types,
file signatures, PDF readability, and DOCX ZIP structure before extraction.

## Matching API

Authenticated users can create job descriptions and compare them with resumes:

```text
POST /api/analysis/jobs
GET /api/analysis/jobs
POST /api/analysis/compare
GET /api/analysis/history
```

The score combines 65% skill coverage and 35% TF-IDF cosine similarity.
Matched skills, missing skills, and improvement suggestions are included
in every analysis result.

## Report exports and multi-job comparison

```text
POST /api/analysis/compare-multiple
GET /api/analysis/reports/:analysis_id.csv
GET /api/analysis/reports/:analysis_id.json
```

CSV and JSON reports contain the compatibility score, matched skills,
missing skills, formula, and improvement suggestions.

## Docker

```powershell
docker build -t smarthire-ai .
docker run --rm -p 5000:5000 --env-file .env smarthire-ai
```

## Production checklist

- Replace `SECRET_KEY` and `JWT_SECRET_KEY` with separate high-entropy values.
- Set `DATABASE_URL` to a PostgreSQL connection string.
- Set `CORS_ORIGINS` to the exact deployed frontend origin.
- Set `RATE_LIMIT_STORAGE_URL` to Redis or another shared limiter backend.
- Run `flask --app run.py db upgrade` before starting the application.

## Live demo

<video src="docs/demo/smarthire-live-demo.webm" controls width="720">
  Your browser does not support the HTML video element.
</video>

![SmartHire dashboard](docs/demo/smarthire-dashboard.png)

![Resume upload and skill extraction](docs/demo/smarthire-analysis.png)

![Explainable compatibility matching](docs/demo/smarthire-matching.png)
