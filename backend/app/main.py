from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.auth import router as auth_router
from app.api.documents import router as documents_router
from app.api.parser import router as parser_router
from app.api.reports import router as reports_router
from app.api.dashboard import router as dashboard_router
from app.api.logs import router as logs_router
from app.core.config import settings
from app.core.database import init_db

app = FastAPI(title="AI Financial Document Parser", version="1.0.0")

allowed_origins = settings.cors_origins_list
if allowed_origins == ["*"]:
    allowed_origins = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://frontend-nu-plum-85.vercel.app",
        "https://frontend-h4nh09rrc-rishik-tiwaris-projects.vercel.app",
    ]
else:
    allowed_origins = allowed_origins + [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://frontend-nu-plum-85.vercel.app",
        "https://frontend-h4nh09rrc-rishik-tiwaris-projects.vercel.app",
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()

app.include_router(auth_router, prefix="/api/auth", tags=["auth"])
app.include_router(documents_router, prefix="/api/documents", tags=["documents"])
app.include_router(parser_router, prefix="/api/parser", tags=["parser"])
app.include_router(reports_router, prefix="/api/reports", tags=["reports"])
app.include_router(dashboard_router, prefix="/api/dashboard", tags=["dashboard"])
app.include_router(logs_router, prefix="/api/logs", tags=["logs"])


@app.get("/health")
def health_check():
    return {"status": "ok"}
