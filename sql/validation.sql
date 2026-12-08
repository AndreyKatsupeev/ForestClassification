-- Контроль числа строк и целостности split.
SELECT 'raw' AS layer,count(*) FROM raw.observations
UNION ALL SELECT 'cleaned',count(*) FROM cleaned.observations
UNION ALL SELECT 'features',count(*) FROM features.observations;
SELECT split,count(*) FROM features.observations GROUP BY split;
SELECT "Cover_Type",count(*) FROM cleaned.observations GROUP BY "Cover_Type" ORDER BY 1;
SELECT count(*) AS missing_features FROM cleaned.observations c
LEFT JOIN features.observations f USING(record_id) WHERE f.record_id IS NULL;
