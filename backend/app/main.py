from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import devices, incidents, metrics, ws
from app.scheduler import runner


@asynccontextmanager
async def lifespan(app: FastAPI):
    await runner.start()
    yield
    await runner.stop()


app = FastAPI(title="Network Fault Detection & Monitoring System", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(devices.router)
app.include_router(metrics.router)
app.include_router(incidents.router)
app.include_router(ws.router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
