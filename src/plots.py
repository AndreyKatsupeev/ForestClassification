"""Графики данных и итоговой оценки, без интерактивного окружения."""
from pathlib import Path
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from src.data import load, LABELS

def main():
    out=Path("artifacts/figures"); out.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({"font.family":"DejaVu Sans","figure.dpi":140,"axes.spines.top":False,"axes.spines.right":False})
    data=load()
    fig,ax=plt.subplots(figsize=(9,4)); counts=data.Cover_Type.value_counts().sort_index()
    ax.bar([LABELS[i] for i in counts.index],counts.values,color="#28765b")
    ax.tick_params(axis="x",rotation=25); ax.set_ylabel("Number of observations"); ax.set_title("Forest cover: class distribution")
    fig.tight_layout(); fig.savefig(out/"classes.png"); plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,4))
    ax.boxplot([data.loc[data.Cover_Type.eq(i),"Elevation"] for i in range(1,8)],tick_labels=range(1,8),showfliers=False)
    ax.set_xlabel("Cover type"); ax.set_ylabel("Elevation, m"); fig.tight_layout(); fig.savefig(out/"elevation.png"); plt.close(fig)
    metrics_path=Path("artifacts/metrics.json")
    if not metrics_path.exists(): return
    metrics=json.loads(metrics_path.read_text())
    fig,ax=plt.subplots(figsize=(8,4)); names=list(metrics["models"])
    ax.bar(names,[metrics["models"][n]["cv_macro_f1"] for n in names],color="#28765b")
    ax.set_ylim(0,1); ax.set_ylabel("3-fold CV macro-F1"); fig.tight_layout(); fig.savefig(out/"models.png"); plt.close(fig)
    matrix=pd.read_csv("artifacts/confusion_matrix.csv",index_col=0)
    fig,ax=plt.subplots(figsize=(7,6)); normalized=matrix.div(matrix.sum(axis=1),axis=0)
    image=ax.imshow(normalized,vmin=0,vmax=1,cmap="Greens")
    for i in range(7):
        for j in range(7): ax.text(j,i,f"{normalized.iloc[i,j]:.2f}",ha="center",va="center",color="white" if normalized.iloc[i,j]>.6 else "black",fontsize=9)
    ax.set_xticks(range(7),range(1,8)); ax.set_yticks(range(7),range(1,8)); ax.set_xlabel("Predicted class"); ax.set_ylabel("Actual class")
    fig.colorbar(image,ax=ax); fig.tight_layout(); fig.savefig(out/"confusion.png"); plt.close(fig)
if __name__=="__main__": main()
