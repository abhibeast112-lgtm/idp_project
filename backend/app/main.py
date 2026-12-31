from fastapi import APIRouter, Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_session
from app.errors import register_error_handlers
from app.routers import admin, ads, auth, feed, flags, tasks

app = FastAPI(title="MIRAGE API", docs_url="/api/docs", openapi_url="/api/openapi.json")
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_error_handlers(app)

# Under /api so these cannot collide with the frontend's page URLs.
api = APIRouter(prefix="/api")
api.include_router(auth.router)
api.include_router(ads.router)
api.include_router(tasks.router)
api.include_router(admin.router)
api.include_router(flags.router)
api.include_router(feed.router)


@api.get("/health")
def health(session: Session = Depends(get_session)):
    session.execute(text("SELECT 1"))
    return {"status": "ok"}


app.include_router(api)
