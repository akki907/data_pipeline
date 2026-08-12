from __future__ import annotations

from fastapi import FastAPI

from src.api.routes import router


app = FastAPI(title="Messy CSV AI Pipeline")
app.include_router(router)

