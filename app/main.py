from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.database import Base, engine
from app.routers import customers, emails, products


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Optionally create tables on startup when AUTO_CREATE_TABLES is enabled."""
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="REST API for managing Supermarket Customers and Products with MySQL.",
    lifespan=lifespan,
)

app.include_router(customers.router)
app.include_router(products.router)
app.include_router(emails.router)


@app.get("/health", tags=["Health"])
def health_check():
    """Simple health check endpoint."""
    return {"status": "ok"}
