import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database.database import init_db
from app.routes.agents import router as agents_router
from app.routes.decisions import router as decisions_router
from app.routes.demo import router as demo_router
from app.routes.simulation import router as simulation_router
from app.routes.ai_analyze import router as ai_analyze_router

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="SignalTrust Backend",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS Configuration
environment = os.getenv("ENVIRONMENT", "development").lower()
frontend_url = os.getenv("FRONTEND_URL", "").strip()
cors_origins_env = os.getenv("CORS_ORIGINS", "").strip()

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

if frontend_url:
    origins.append(frontend_url.rstrip("/"))

if cors_origins_env:
    for o in cors_origins_env.split(","):
        cleaned = o.strip().rstrip("/")
        if cleaned and cleaned not in origins:
            origins.append(cleaned)

# In development mode without specific frontend config, allow all origins
if environment == "development" and not frontend_url and not cors_origins_env:
    allow_origins = ["*"]
else:
    allow_origins = origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agents_router)
app.include_router(decisions_router)
app.include_router(simulation_router)
app.include_router(demo_router)
app.include_router(ai_analyze_router)


@app.get("/")
def root():
    return "SignalTrust Backend Running"
