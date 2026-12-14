"""REST API; модель загружается один раз, схема совпадает с обучением."""
from contextlib import asynccontextmanager
import os
from pathlib import Path
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from src.data import FEATURES, LABELS, validate, engineer

@asynccontextmanager
async def lifespan(app):
    path=Path(os.environ.get("MODEL_PATH","artifacts/model.joblib"))
    app.state.bundle=joblib.load(path) if path.exists() else None
    yield

app=FastAPI(title="Forest landscape classifier",lifespan=lifespan)
class Observation(BaseModel):
    model_config=ConfigDict(extra="forbid")
    features: dict[str, float]=Field(description="Ровно 54 исходных признака Covertype")

@app.get("/health")
def health(): return {"status":"ok","model_loaded":app.state.bundle is not None}

@app.post("/predict")
def predict(observation:Observation):
    if set(observation.features)!=set(FEATURES):
        raise HTTPException(422,"Требуются ровно 54 именованных признака Covertype")
    frame=pd.DataFrame([observation.features],columns=FEATURES)
    try: validate(frame,target=False)
    except ValueError as exc: raise HTTPException(422,str(exc)) from exc
    bundle=app.state.bundle
    if bundle is None: raise HTTPException(503,"Модель ещё не обучена")
    X=engineer(frame)[bundle["model_features"]]
    model=bundle["model"]; label=int(model.predict(X)[0])
    return {"cover_type":label,"cover_name":LABELS[label],"probabilities":{str(int(k)):float(v) for k,v in zip(model.classes_,model.predict_proba(X)[0])}}

@app.get("/features/{record_id}")
def stored_features(record_id: int):
    from src.feature_store import OnlineStore
    from redis.exceptions import RedisError
    if record_id < 0: raise HTTPException(422, "record_id должен быть неотрицательным")
    try: record = OnlineStore().get(record_id)
    except RedisError as exc: raise HTTPException(503, "Online Feature Store недоступен") from exc
    if record is None: raise HTTPException(404, "Признаки не найдены: выполните materialize или producer")
    return record

@app.post("/predict/stored/{record_id}")
def predict_stored(record_id: int):
    record = stored_features(record_id)
    result = predict(Observation(features=record['raw_features']))
    return {**result, 'record_id':record_id, 'feature_version':record['feature_version'],
            'available_at':record['available_at']}
