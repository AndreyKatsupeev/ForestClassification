"""Загрузка настоящих raw, cleaned и features слоёв в PostgreSQL."""
import os
import io
import pandas as pd
from src.data import load, engineer, FEATURES, TARGET

def main():
    try:
        import psycopg
        modern=True
    except ImportError:
        import psycopg2 as psycopg
        modern=False
    raw=load(); raw.index.name="record_id"
    clean=pd.read_csv("data/processed/clean.csv.gz",index_col="record_id")
    features=engineer(clean[FEATURES]).join(clean[[TARGET,"split"]])
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        cursor=conn.cursor()
        execute=cursor.execute
        for schema,frame in [("raw",raw),("cleaned",clean),("features",features)]:
            execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
            columns=['"record_id" BIGINT PRIMARY KEY']
            for col in frame:
                dtype="TEXT" if col=="split" else "DOUBLE PRECISION" if frame[col].dtype.kind=="f" else "INTEGER"
                columns.append(f'"{col}" {dtype} NOT NULL')
            execute(f'CREATE TABLE IF NOT EXISTS "{schema}".observations ({", ".join(columns)})')
            execute(f'TRUNCATE "{schema}".observations')
            names=["record_id"]+list(frame.columns)
            quoted=", ".join('"'+c+'"' for c in names)
            if modern:
                with cursor.copy(f'COPY "{schema}".observations ({quoted}) FROM STDIN') as copy:
                    for row in frame.itertuples(index=True,name=None): copy.write_row(row)
            else:
                stream=io.StringIO(); frame.to_csv(stream,header=False,index=True); stream.seek(0)
                cursor.copy_expert(f'COPY "{schema}".observations ({quoted}) FROM STDIN WITH CSV',stream)
            print(schema,len(frame),flush=True)
if __name__=="__main__": main()
