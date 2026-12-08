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
    from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
    fig,ax=plt.subplots(figsize=(11,4)); ax.set_xlim(0,11); ax.set_ylim(0,4); ax.axis("off")
    boxes={"source":(.1,2.7,"UCI gzip"),"prepare":(2.3,2.7,"Validation\nEDA + split"),"features":(4.5,2.7,"Feature\nengineering"),"training":(6.7,2.7,"Train CV\nFinal model"),"api":(8.9,2.7,"Joblib\nFastAPI"),"raw":(.1,.4,"PostgreSQL\nraw"),"clean":(2.3,.4,"PostgreSQL\ncleaned"),"store":(4.5,.4,"PostgreSQL\nfeatures"),"evaluation":(6.7,.4,"Test metrics\nError analysis"),"monitor":(8.9,.4,"Monitoring\nplan")}
    for key,(x,y,label) in boxes.items():
        ax.add_patch(FancyBboxPatch((x,y),1.9,.9,boxstyle="round,pad=0.02",facecolor="#e6efe9",edgecolor="#28765b"))
        ax.text(x+.95,y+.45,label,ha="center",va="center",fontsize=11)
    for a,b in [("source","prepare"),("prepare","features"),("features","training"),("training","api")]:
        x,y,_=boxes[a];xx,yy,_=boxes[b];ax.add_patch(FancyArrowPatch((x+1.92,y+.45),(xx-.04,yy+.45),arrowstyle="->",mutation_scale=12,color="#28765b"))
    for a,b in [("source","raw"),("prepare","clean"),("features","store"),("training","evaluation"),("api","monitor")]:
        x,y,_=boxes[a];xx,yy,_=boxes[b];ax.add_patch(FancyArrowPatch((x+.95,y-.02),(xx+.95,yy+.94),arrowstyle="->",mutation_scale=12,color="#28765b",linestyle="--" if b=="monitor" else "-"))
    fig.tight_layout(); fig.savefig("docs/architecture.png"); plt.close(fig)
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
