"""Единая схема данных и преобразования для обучения и API."""
from pathlib import Path
import numpy as np
import pandas as pd

NUMERIC = ["Elevation", "Aspect", "Slope", "Horizontal_Distance_To_Hydrology",
           "Vertical_Distance_To_Hydrology", "Horizontal_Distance_To_Roadways",
           "Hillshade_9am", "Hillshade_Noon", "Hillshade_3pm", "Horizontal_Distance_To_Fire_Points"]
BINARY = [f"Wilderness_Area_{i}" for i in range(1,5)] + [f"Soil_Type_{i}" for i in range(1,41)]
FEATURES = NUMERIC + BINARY
TARGET = "Cover_Type"
LABELS = {1:"Spruce/Fir",2:"Lodgepole Pine",3:"Ponderosa Pine",4:"Cottonwood/Willow",5:"Aspen",6:"Douglas-fir",7:"Krummholz"}
DEFAULT_DATA = Path("data/raw/covertype/covtype.data.gz")

def validate(frame, target=True):
    expected = FEATURES + ([TARGET] if target else [])
    if list(frame.columns) != expected:
        raise ValueError("Неверные столбцы или их порядок")
    if frame.empty or frame.isna().any().any():
        raise ValueError("Пустые данные или пропуски")
    if not np.isfinite(frame.to_numpy()).all():
        raise ValueError("Неконечные значения")
    if not frame[BINARY].isin([0,1]).all().all():
        raise ValueError("Бинарные признаки должны быть 0/1")
    for prefix in ("Wilderness_Area_", "Soil_Type_"):
        if not frame[[c for c in BINARY if c.startswith(prefix)]].sum(axis=1).eq(1).all():
            raise ValueError("В каждой one-hot группе должна быть одна единица")
    bounds = {"Elevation":(0,9000), "Aspect":(0,360), "Slope":(0,90),
              **{c:(0,255) for c in NUMERIC if c.startswith("Hillshade")}}
    for col,(low,high) in bounds.items():
        if not frame[col].between(low,high).all():
            raise ValueError(f"Значение вне допустимого диапазона: {col}")
    for col in [c for c in NUMERIC if c.startswith("Horizontal_")]:
        if (frame[col] < 0).any():
            raise ValueError(f"Отрицательное расстояние: {col}")
    if target and not frame[TARGET].isin(range(1,8)).all():
        raise ValueError("Неизвестный класс")

def load(path=DEFAULT_DATA):
    frame = pd.read_csv(path, header=None, names=FEATURES+[TARGET], dtype="int32")
    validate(frame)
    return frame

def engineer(frame):
    result=frame.copy()
    radians=np.deg2rad(result["Aspect"])
    result["Aspect_sin"]=np.sin(radians)
    result["Aspect_cos"]=np.cos(radians)
    result["Distance_To_Hydrology"]=np.hypot(result["Horizontal_Distance_To_Hydrology"],result["Vertical_Distance_To_Hydrology"])
    result["Hillshade_range"]=result[["Hillshade_9am","Hillshade_Noon","Hillshade_3pm"]].max(axis=1)-result[["Hillshade_9am","Hillshade_Noon","Hillshade_3pm"]].min(axis=1)
    return result
