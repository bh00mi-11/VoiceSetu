import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from routes.voice import router as voice_router

app = FastAPI(
    title="EDI Voice Assistant API",
    description="Multilingual AI Voice Assistant for Maharashtra Government Welfare Portals",
    version="1.0.0"
)

# ── CORS ──────────────────────────────────────────────────────────────────────
# FIX: Added wildcard origin for development so any local port works.
# Lock this down to specific origins in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # dev: allow all; change to specific URL in prod
    allow_credentials=False,      # must be False when allow_origins=["*"]
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Global error handler — returns JSON instead of crashing silently ──────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"success": False, "error": str(exc), "type": type(exc).__name__}
    )

app.include_router(voice_router, prefix="/voice", tags=["Voice"])

@app.get("/")
async def root():
    return {
        "message": "EDI Voice Assistant API is running",
        "docs":    "/docs",
        "health":  "/voice/health"
    }
