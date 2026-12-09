from contextlib import asynccontextmanager
from os import getenv

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from maintai.api.schemas import HealthOut, PredictionOut, SensorReading
from maintai.api.security import require_api_key
from maintai.predict import Predictor


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        app.state.predictor = Predictor.load()
    except FileNotFoundError:
        app.state.predictor = None
    yield


app = FastAPI(title="MaintAI API", lifespan=lifespan)
origins = getenv("MAINTAI_CORS_ORIGINS", "http://localhost:5500,http://127.0.0.1:5500")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in origins.split(",") if origin.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
)


@app.get("/health", response_model=HealthOut)
def health(request: Request):
    return {"status": "ok", "model_loaded": request.app.state.predictor is not None}


@app.post("/v1/predict", response_model=PredictionOut, dependencies=[Depends(require_api_key)])
def predict(reading: SensorReading, request: Request):
    predictor = request.app.state.predictor
    if predictor is None:
        raise HTTPException(503, "Entraînez le modèle puis redémarrez le serveur.")
    return predictor.predict(reading.model_dump())
