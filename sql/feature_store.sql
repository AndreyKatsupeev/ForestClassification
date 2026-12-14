-- Время доступности признаков, а не неизвестная дата полевого наблюдения.
CREATE SCHEMA IF NOT EXISTS feature_store;
CREATE SCHEMA IF NOT EXISTS enrichment;
CREATE TABLE IF NOT EXISTS enrichment.wilderness_areas (
 area_id integer PRIMARY KEY CHECK(area_id BETWEEN 1 AND 4),
 name text NOT NULL, source_url text NOT NULL, fetched_at timestamptz NOT NULL,
 source_sha256 text NOT NULL
);
CREATE TABLE IF NOT EXISTS feature_store.history (
 record_id bigint NOT NULL CHECK(record_id >= 0),
 feature_version text NOT NULL CHECK(feature_version = 'v1'),
 available_at timestamptz NOT NULL,
 raw_features jsonb NOT NULL,
 engineered_features jsonb NOT NULL,
 context jsonb NOT NULL DEFAULT '{}',
 PRIMARY KEY(record_id, feature_version, available_at)
);
-- Пять ключевых признаков доступны как типизированные SQL-столбцы.
ALTER TABLE feature_store.history ADD COLUMN IF NOT EXISTS elevation_m double precision
 GENERATED ALWAYS AS ((raw_features->>'Elevation')::double precision) STORED NOT NULL;
ALTER TABLE feature_store.history ADD COLUMN IF NOT EXISTS slope_deg double precision
 GENERATED ALWAYS AS ((raw_features->>'Slope')::double precision) STORED NOT NULL;
ALTER TABLE feature_store.history ADD COLUMN IF NOT EXISTS aspect_deg double precision
 GENERATED ALWAYS AS ((raw_features->>'Aspect')::double precision) STORED NOT NULL;
ALTER TABLE feature_store.history ADD COLUMN IF NOT EXISTS water_distance_m double precision
 GENERATED ALWAYS AS ((raw_features->>'Horizontal_Distance_To_Hydrology')::double precision) STORED NOT NULL;
ALTER TABLE feature_store.history ADD COLUMN IF NOT EXISTS road_distance_m double precision
 GENERATED ALWAYS AS ((raw_features->>'Horizontal_Distance_To_Roadways')::double precision) STORED NOT NULL;
CREATE TABLE IF NOT EXISTS feature_store.inbox (
 event_id uuid PRIMARY KEY,
 payload_sha256 text NOT NULL,
 topic text NOT NULL, partition_id integer NOT NULL, kafka_offset bigint NOT NULL,
 processed_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(topic, partition_id, kafka_offset)
);
CREATE INDEX IF NOT EXISTS feature_history_latest
 ON feature_store.history(feature_version, record_id, available_at DESC);
-- Исторический backfill повторяем при одинаковом available_at.
-- Исходные 54 и четыре производных берутся из того же ETL, что обучение.
CREATE OR REPLACE FUNCTION feature_store.backfill(
 p_available_at timestamptz, p_start bigint DEFAULT 0, p_limit integer DEFAULT 1000
) RETURNS bigint LANGUAGE plpgsql AS $$
DECLARE affected bigint;
BEGIN
 IF p_limit < 1 OR p_start < 0 THEN RAISE EXCEPTION 'Invalid backfill range'; END IF;
 IF EXISTS (SELECT 1 FROM enrichment.wilderness_areas WHERE fetched_at > p_available_at)
 THEN RAISE EXCEPTION 'Enrichment was not available at requested time'; END IF;
 INSERT INTO feature_store.history
 (record_id, feature_version, available_at, raw_features, engineered_features, context)
 SELECT f.record_id, 'v1', p_available_at,
   to_jsonb(f) - ARRAY['record_id','Cover_Type','split','Aspect_sin','Aspect_cos','Distance_To_Hydrology','Hillshade_range'],
   jsonb_build_object('Aspect_sin',f."Aspect_sin",'Aspect_cos',f."Aspect_cos",
     'Distance_To_Hydrology',f."Distance_To_Hydrology",'Hillshade_range',f."Hillshade_range"),
   coalesce((SELECT jsonb_build_object('wilderness_name',w.name,'source_url',w.source_url,
       'source_sha256',w.source_sha256,'fetched_at',w.fetched_at)
     FROM enrichment.wilderness_areas w WHERE
     (to_jsonb(f)->>('Wilderness_Area_' || w.area_id))::integer = 1), '{}')
 FROM features.observations f WHERE f.record_id >= p_start
 ORDER BY f.record_id LIMIT p_limit
 ON CONFLICT DO NOTHING;
 GET DIAGNOSTICS affected = ROW_COUNT;
 RETURN affected;
END $$;
