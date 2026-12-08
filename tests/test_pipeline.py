"""Сквозной запуск на маленьком реальном фрагменте без изменения рабочих артефактов."""
import json
from pathlib import Path
import sys
import pandas as pd
from src.data import FEATURES, TARGET, DEFAULT_DATA
from src import prepare, train

def test_prepare_train_reload(tmp_path,monkeypatch):
    frame=pd.read_csv(DEFAULT_DATA,header=None,names=FEATURES+[TARGET],nrows=15120)
    sample=frame.groupby(TARGET,group_keys=False).sample(n=45,random_state=42)
    path=tmp_path/"input.csv.gz"; sample.to_csv(path,index=False,header=False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys,"argv",["prepare","--data",str(path)])
    prepare.main()
    quality=json.loads(Path("artifacts/data_quality.json").read_text())
    assert quality["clean_rows"]==315
    assert quality["train_rows"]+quality["test_rows"]==315
    monkeypatch.setattr(sys,"argv",["train","--sample","0","--jobs","1"])
    train.main()
    metrics=json.loads(Path("artifacts/metrics.json").read_text())
    assert len(metrics["models"])==4
    assert 0<=metrics["test_macro_f1"]<=1
    assert Path("artifacts/model.joblib").exists()
    predictions=pd.read_csv("artifacts/test_predictions.csv")
    assert len(predictions)==quality["test_rows"]
    assert set(predictions.actual)==set(range(1,8))
    # Возобновление должно сохранять те же прогнозы без повторного CV и final fit.
    first=predictions.copy()
    monkeypatch.setattr(sys,"argv",["train","--sample","0","--jobs","1","--resume"])
    train.main()
    pd.testing.assert_frame_equal(first,pd.read_csv("artifacts/test_predictions.csv"))
