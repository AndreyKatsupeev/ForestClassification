-- Контроль числа строк и целостности split.
SELECT 'raw' AS layer,count(*) FROM raw.observations
UNION ALL SELECT 'cleaned',count(*) FROM cleaned.observations
UNION ALL SELECT 'features',count(*) FROM features.observations;
SELECT split,count(*) FROM features.observations GROUP BY split;
SELECT "Cover_Type",count(*) FROM cleaned.observations GROUP BY "Cover_Type" ORDER BY 1;
SELECT count(*) AS missing_features FROM cleaned.observations c
LEFT JOIN features.observations f USING(record_id) WHERE f.record_id IS NULL;

-- Дополнительный блок: история, обогащение и отсутствие target leakage.
SELECT feature_version, count(*) AS history_rows,
       min(available_at), max(available_at)
FROM feature_store.history GROUP BY feature_version;
SELECT count(*) AS wilderness_areas FROM enrichment.wilderness_areas;
SELECT count(*) AS target_leaks FROM feature_store.history
WHERE raw_features ? 'Cover_Type' OR raw_features ? 'split'
   OR engineered_features ? 'Cover_Type' OR engineered_features ? 'split';
SELECT record_id,
       (SELECT count(*) FROM jsonb_object_keys(raw_features)) AS raw_count,
       (SELECT count(*) FROM jsonb_object_keys(engineered_features)) AS derived_count
FROM feature_store.history ORDER BY record_id LIMIT 5;
SELECT count(*) AS processed_unique_events FROM feature_store.inbox;
