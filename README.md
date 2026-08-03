# AI Financial Document Parser & Report Generation System

## Overview
This project is a full-stack prototype for uploading financial documents, classifying them, extracting structured financial fields, reviewing them, and presenting results through a dashboard.
- **Live Web Application (Frontend):** https://frontend-nu-plum-85.vercel.app
- **Live API Server (Backend):** https://maincorrem-backend.loca.lt
- **Backend Health Check:** https://maincorrem-backend.loca.lt/health

## Tech Stack
- Frontend: React + Vite + React Router
- Backend: FastAPI + MongoDB 
- Auth: JWT + bcrypt
- File handling: multipart uploads

## Features
- User registration and login
- Secure document upload
- Document classification
- Basic OCR/parsing pipeline
- Manual review workflow
- Dashboard summary
- Audit logging

## Run Locally
### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## API Endpoints
- POST /api/auth/register
- POST /api/auth/login
- GET /api/auth/profile
- POST /api/documents/upload
- GET /api/documents
- POST /api/parser/process/{document_id}
- GET /api/dashboard

## Notes
This is a production-ready prototype with simplified parsing logic.
