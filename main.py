"""
main.py
-------
Study Buddy — FastAPI application entry point.
Configures CORS, mounts static files, includes routers, and creates DB tables.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse

from database import create_tables
from routers import auth, notes, quiz


app = FastAPI(
    title="Study Buddy API",
    description="AI-powered notes summarizer and quiz generator for students.",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# CORS — allow all origins in development; tighten for production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    create_tables()
    print("Study Buddy API started -- database tables created.")


app.include_router(auth.router)
app.include_router(notes.router)
app.include_router(quiz.router)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", include_in_schema=False)
def root():
    """Redirect browser visits to the login page."""
    return RedirectResponse(url="/static/login.html")


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "Study Buddy API"}
