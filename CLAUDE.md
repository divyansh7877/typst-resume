# Typst Resume Generator

## Overview
An app that takes a job description and personal details, uses AI to extract key information, and generates a customized Typst-based resume and cover letter.

## Tech Stack
- **Backend**: Python FastAPI
- **AI**: OpenAI GPT-4o
- **Typing**: Typst CLI for PDF rendering
- **Frontend**: React + TypeScript + Vite + Bun

## Architecture
```
frontend-react (React + Vite + Bun)
    ↓ POST /generate
backend (FastAPI)
    ↓ AI extract key info
Typst templates (.typ)
    ↓ typst compile
PDF outputs (resume + cover letter)
```

## API Endpoints
- `POST /generate` - Takes job description + personal details, returns download links
- `GET /download/{filename}` - Download generated files
- `GET /health` - Health check

## Files
- `backend/main.py` - FastAPI app
- `backend/templates/` - Typst template files
- `frontend-react/` - React frontend (Bun + Vite)
- `backend/templates/resume.typ` - Resume template (boilerplate)
- `backend/templates/cover-letter.typ` - Cover letter template (boilerplate)

## Running
```bash
# Backend
cd backend
pip install -r requirements.txt
export ANTHROPIC_API_KEY="your-key"
uvicorn main:app --reload

# Frontend
cd frontend-react
bun install
bun dev
```

## Templates
The Typst templates are boilerplates. User will provide custom templates to replace them.
