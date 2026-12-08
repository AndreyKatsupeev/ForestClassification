import numpy as np
import pandas as pd
import pytest
from src.data import FEATURES,TARGET,engineer,validate

def example():
    row=dict.fromkeys(FEATURES,0)
    row.update(Elevation=2500,Aspect=90,Slope=10,Wilderness_Area_1=1,Soil_Type_1=1)
    return pd.DataFrame([row],columns=FEATURES)

def test_valid_and_engineering():
    x=example(); validate(x,target=False)
    out=engineer(x)
    assert np.isclose(out.Aspect_sin.iloc[0],1)
    assert out.Distance_To_Hydrology.iloc[0]==0
    assert list(x.columns)==FEATURES

@pytest.mark.parametrize("column,value",[("Slope",91),("Aspect",-1),("Hillshade_9am",256),("Soil_Type_1",2),("Elevation",np.nan),("Horizontal_Distance_To_Hydrology",-1)])
def test_reject_bad_values(column,value):
    x=example(); x[column]=value
    with pytest.raises(ValueError): validate(x,target=False)

def test_reject_bad_one_hot():
    x=example(); x["Soil_Type_2"]=1
    with pytest.raises(ValueError): validate(x,target=False)

def test_target():
    x=example(); x[TARGET]=8
    with pytest.raises(ValueError): validate(x)
