"""EDA, дедупликация и фиксированные train/test идентификаторы."""
import argparse
import hashlib
import json
from pathlib import Path
import pandas as pd
from sklearn.model_selection import train_test_split
from src.data import load, DEFAULT_DATA, TARGET, NUMERIC, BINARY

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--data",default=str(DEFAULT_DATA))
    args=parser.parse_args()
    raw=load(args.data)
    out=Path("artifacts"); out.mkdir(exist_ok=True)
    raw[BINARY].agg(["sum","mean"]).T.to_csv(out/"categorical_summary.csv")
    raw[NUMERIC].describe().to_csv(out/"numeric_summary.csv")
    raw[NUMERIC].corr().to_csv(out/"correlations.csv")
    conflicts=raw.groupby([c for c in raw if c != TARGET])[TARGET].nunique().gt(1).sum()
    if conflicts: raise ValueError("Есть одинаковые признаки с разными классами: нужен отдельный разбор")
    clean=raw.drop_duplicates().copy()
    clean.index.name="record_id"
    train,test=train_test_split(clean.index,test_size=.2,stratify=clean[TARGET],random_state=42)
    split=pd.Series("train",index=clean.index,name="split"); split.loc[test]="test"
    Path("data/processed").mkdir(parents=True,exist_ok=True)
    clean.join(split).to_csv("data/processed/clean.csv.gz",compression="gzip")
    stats={"raw_rows":len(raw),"clean_rows":len(clean),"duplicates_removed":len(raw)-len(clean),
           "conflicting_feature_vectors":int(conflicts),"missing_values":int(raw.isna().sum().sum()),
           "class_counts":{str(k):int(v) for k,v in clean[TARGET].value_counts().sort_index().items()},
           "train_rows":len(train),"test_rows":len(test),"seed":42,
           "source_sha256":hashlib.sha256(Path(args.data).read_bytes()).hexdigest()}
    for col in NUMERIC:
        q1,q3=clean[col].quantile([.25,.75]); iqr=q3-q1
        stats.setdefault("iqr_outliers",{})[col]=int(((clean[col]<q1-1.5*iqr)|(clean[col]>q3+1.5*iqr)).sum())
    (out/"data_quality.json").write_text(json.dumps(stats,indent=2))
    print(json.dumps(stats,indent=2))
if __name__=="__main__": main()
