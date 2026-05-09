from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import audit, health, llm_config
from app.db.session import engine
from app.engine.loader import get_rule_loader
from app.models.base import Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    loader = get_rule_loader()
    loader.load_all()
    app.state.rule_loader = loader
    yield


app = FastAPI(
    title="GEO-API",
    description="DSO/SEO/GEO 三源融合内容审核与改写平台",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(audit.router, prefix="/api")
app.include_router(health.router, prefix="/api")
app.include_router(llm_config.router, prefix="/api")
