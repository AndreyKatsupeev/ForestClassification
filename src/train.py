"""Воспроизводимый поиск: 4 алгоритма, CV только на train, один итоговый test."""
import argparse
import json
import platform
import time
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import sklearn
from scipy.stats import binomtest
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score, balanced_accuracy_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from src.data import FEATURES, TARGET, engineer

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--sample",type=int,default=30000,help="Размер train для CV; 0 = вся train")
    p.add_argument("--jobs",type=int,default=2)
    p.add_argument("--resume",action="store_true",help="Использовать проверенный кэш CV и финальной модели")
    args=p.parse_args()
    data=pd.read_csv("data/processed/clean.csv.gz",index_col="record_id")
    train=data[data.split.eq("train")]; test=data[data.split.eq("test")]
    if args.sample and args.sample<len(train):
        train,_=train_test_split(train,train_size=args.sample,stratify=train[TARGET],random_state=42)
    X=engineer(train[FEATURES]); y=train[TARGET]
    Xt=engineer(test[FEATURES]); yt=test[TARGET]
    cv=list(StratifiedKFold(3,shuffle=True,random_state=42).split(X,y))
    models={
      "logistic":(make_pipeline(StandardScaler(),LogisticRegression(max_iter=1500)),{"logisticregression__C":[.1,1.0]}),
      "tree":(DecisionTreeClassifier(random_state=42),{"max_depth":[15,30],"min_samples_leaf":[2,5]}),
      "forest":(RandomForestClassifier(n_estimators=150,random_state=42,n_jobs=1),{"max_features":[.5,1.0],"min_samples_leaf":[1,3]}),
      "boosting":(HistGradientBoostingClassifier(max_iter=150,random_state=42),{"max_leaf_nodes":[15,31],"learning_rate":[.1,.2]})}
    out=Path("artifacts"); out.mkdir(exist_ok=True)
    import hashlib
    manifest={"processed_sha256":hashlib.sha256(Path("data/processed/clean.csv.gz").read_bytes()).hexdigest(),"sample":args.sample,"seed":42,"features":list(X.columns),"sklearn":sklearn.__version__}
    manifest_path=out/"cv_manifest.json"
    if args.resume and (not manifest_path.exists() or json.loads(manifest_path.read_text())!=manifest):
        raise ValueError("Кэш CV не соответствует данным, признакам или версиям")
    manifest_path.write_text(json.dumps(manifest,indent=2))
    results={}; fitted={}
    for name,(model,grid) in models.items():
        start=time.perf_counter()
        cache=out/f"cv_{name}.csv"
        if args.resume and cache.exists():
            import ast
            cached=pd.read_csv(cache)
            best=cached.loc[cached.mean_test_score.idxmax()]
            params=ast.literal_eval(best["params"])
            fitted[name]=clone(model).set_params(**params)
            results[name]={"cv_macro_f1":float(best.mean_test_score),"params":params,"seconds":None,"restored_from_cv_cache":True}
            print("CV cache",name,results[name],flush=True)
            continue
        search=GridSearchCV(model,grid,scoring="f1_macro",cv=cv,n_jobs=args.jobs,refit=True,error_score="raise")
        search.fit(X,y)
        fitted[name]=search.best_estimator_
        results[name]={"cv_macro_f1":float(search.best_score_),"params":search.best_params_,"seconds":time.perf_counter()-start}
        pd.DataFrame(search.cv_results_).to_csv(out/f"cv_{name}.csv",index=False)
        print(name,results[name],flush=True)
    winner=max(results,key=lambda n: results[n]["cv_macro_f1"])
    # Выбор модели завершён до обращения к test. Переобучаем на полной train.
    full=data[data.split.eq("train")]
    Xfull=engineer(full[FEATURES]); yfull=full[TARGET]
    print("Final fit:",winner,len(full),"rows",flush=True)
    final_model=clone(fitted[winner])
    if winner=="forest": final_model.set_params(n_jobs=args.jobs)
    final_checkpoint=out/"final_checkpoint.joblib"
    if args.resume and final_checkpoint.exists():
        checkpoint=joblib.load(final_checkpoint)
        if checkpoint["manifest"]!=manifest or checkpoint["winner"]!=winner: raise ValueError("Неверный кэш модели")
        final=checkpoint["model"]
    else:
        final=final_model.fit(Xfull,yfull)
        joblib.dump({"model":final,"winner":winner,"manifest":manifest},final_checkpoint,compress=3)
    print("Final baseline fit",flush=True)
    baseline=clone(fitted["logistic"]).fit(Xfull,yfull)
    pred=final.predict(Xt); basepred=baseline.predict(Xt)
    report=classification_report(yt,pred,output_dict=True,zero_division=0)
    pd.DataFrame(confusion_matrix(yt,pred,labels=range(1,8)),index=range(1,8),columns=range(1,8)).to_csv(out/"confusion_matrix.csv")
    pd.DataFrame({"record_id":test.index,"actual":yt.to_numpy(),"predicted":pred,"baseline":basepred}).to_csv(out/"test_predictions.csv",index=False)
    # Предопределённые абляции на тех же CV-разбиениях, без test.
    from sklearn.model_selection import cross_val_score
    experiments={}
    def scores(est,features): return cross_val_score(est,features,y,cv=cv,scoring="f1_macro",n_jobs=args.jobs)
    ref=clone(fitted["forest"])
    print("Train CV ablations",flush=True)
    engineered=scores(ref,X)
    raw=scores(ref,train[FEATURES])
    no_soil=scores(ref,X.drop(columns=[c for c in X if c.startswith("Soil_Type_")]))
    balanced=scores(clone(ref).set_params(class_weight="balanced"),X)
    for name,a,b in [("soil_improves_macro_f1",engineered,no_soil),("engineering_improves_macro_f1",engineered,raw),("weighting_improves_macro_f1",balanced,engineered)]:
        delta=a-b
        experiments[name]={"fold_deltas":delta.tolist(),"mean_delta":float(delta.mean()),"criterion":"mean delta >= 0.005 and all 3 fold deltas > 0", "supported":bool(delta.mean()>=.005 and (delta>0).all())}
    # Парное сравнение ошибок; случайные соседние участки не независимы, поэтому p-value лишь exploratory.
    wins=int(((pred==yt)&(basepred!=yt)).sum()); losses=int(((pred!=yt)&(basepred==yt)).sum())
    timing=[]
    for _ in range(100):
        start=time.perf_counter(); final.predict(Xt.iloc[:1]); timing.append((time.perf_counter()-start)*1000)
    sample=Xt.sample(min(1000,len(Xt)),random_state=42)
    importance=permutation_importance(final,sample,yt.loc[sample.index],n_repeats=3,random_state=42,scoring="f1_macro",n_jobs=1)
    pd.DataFrame({"feature":Xt.columns,"importance":importance.importances_mean,"std":importance.importances_std}).sort_values("importance",ascending=False).to_csv(out/"feature_importance.csv",index=False)
    metadata={"winner":winner,"selection":"3-fold train CV macro-F1", "search_train_rows":len(train),"final_train_rows":len(full),"test_rows":len(test),"models":results,"test_macro_f1":float(f1_score(yt,pred,average="macro")),"test_balanced_accuracy":float(balanced_accuracy_score(yt,pred)),"classification_report":report,"hypotheses":experiments,"paired_comparison":{"wins":wins,"losses":losses,"exploratory_p_value":float(binomtest(wins,wins+losses,.5).pvalue) if wins+losses else 1.0},"latency_p95_ms":float(np.percentile(timing,95)),"versions":{"python":platform.python_version(),"sklearn":sklearn.__version__,"pandas":pd.__version__,"numpy":np.__version__}}
    metadata["baseline_test_macro_f1"]=float(f1_score(yt,basepred,average="macro"))
    metadata["acceptance"]={"macro_f1":metadata["test_macro_f1"]>=.75,"balanced_accuracy":metadata["test_balanced_accuracy"]>=.75,"baseline_delta":metadata["test_macro_f1"]-metadata["baseline_test_macro_f1"]>=.05,"local_latency":metadata["latency_p95_ms"]<100}
    joblib.dump({"model":final,"raw_features":FEATURES,"model_features":list(X.columns),"metadata":metadata},out/"model.joblib",compress=3)
    restored=joblib.load(out/"model.joblib")
    np.testing.assert_array_equal(restored["model"].predict(Xt.iloc[:20]),pred[:20])
    (out/"metrics.json").write_text(json.dumps(metadata,indent=2))
    print(json.dumps({k:metadata[k] for k in ("winner","test_macro_f1","test_balanced_accuracy","latency_p95_ms")},indent=2))
if __name__=="__main__": main()
