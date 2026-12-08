from fastapi.testclient import TestClient
from api.main import app
from tests.test_data import example

def test_api_validation_and_health():
    with TestClient(app) as client:
        assert client.get("/health").status_code==200
        assert client.post("/predict",json={"features":{}}).status_code==422
        row=example().iloc[0].to_dict(); row["Slope"]=100
        assert client.post("/predict",json={"features":row}).status_code==422

def test_prediction_or_unavailable():
    with TestClient(app) as client:
        response=client.post("/predict",json={"features":example().iloc[0].to_dict()})
        if client.get("/health").json()["model_loaded"]:
            assert response.status_code==200
            body=response.json()
            assert body["cover_type"] in range(1,8)
            assert abs(sum(body["probabilities"].values())-1)<1e-6
        else: assert response.status_code==503


def test_predict_with_saved_model(tmp_path,monkeypatch):
    import joblib
    import pandas as pd
    from sklearn.dummy import DummyClassifier
    from src.data import engineer, FEATURES
    raw=pd.concat([example(),example()],ignore_index=True)
    X=engineer(raw)
    model=DummyClassifier(strategy="prior").fit(X,[1,2])
    path=tmp_path/"model.joblib"
    joblib.dump({"model":model,"model_features":list(X.columns)},path)
    monkeypatch.setenv("MODEL_PATH",str(path))
    with TestClient(app) as client:
        response=client.post("/predict",json={"features":example().iloc[0].to_dict()})
        assert response.status_code==200
        assert response.json()["probabilities"]=={"1":0.5,"2":0.5}
        assert response.json()["cover_name"] in ["Spruce/Fir","Lodgepole Pine"]
