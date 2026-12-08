--
-- PostgreSQL database dump
--

\restrict UyYafNK0Q6nmkLPgGHEIW6ny5efBR04szwexFCnmWbmhjVJfiXOe5ZTweUQlCew

-- Dumped from database version 18.7
-- Dumped by pg_dump version 18.7

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'SQL_ASCII';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: cleaned; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA cleaned;


--
-- Name: features; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA features;


--
-- Name: raw; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA raw;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: observations; Type: TABLE; Schema: cleaned; Owner: -
--

CREATE TABLE cleaned.observations (
    record_id bigint NOT NULL,
    "Elevation" integer NOT NULL,
    "Aspect" integer NOT NULL,
    "Slope" integer NOT NULL,
    "Horizontal_Distance_To_Hydrology" integer NOT NULL,
    "Vertical_Distance_To_Hydrology" integer NOT NULL,
    "Horizontal_Distance_To_Roadways" integer NOT NULL,
    "Hillshade_9am" integer NOT NULL,
    "Hillshade_Noon" integer NOT NULL,
    "Hillshade_3pm" integer NOT NULL,
    "Horizontal_Distance_To_Fire_Points" integer NOT NULL,
    "Wilderness_Area_1" integer NOT NULL,
    "Wilderness_Area_2" integer NOT NULL,
    "Wilderness_Area_3" integer NOT NULL,
    "Wilderness_Area_4" integer NOT NULL,
    "Soil_Type_1" integer NOT NULL,
    "Soil_Type_2" integer NOT NULL,
    "Soil_Type_3" integer NOT NULL,
    "Soil_Type_4" integer NOT NULL,
    "Soil_Type_5" integer NOT NULL,
    "Soil_Type_6" integer NOT NULL,
    "Soil_Type_7" integer NOT NULL,
    "Soil_Type_8" integer NOT NULL,
    "Soil_Type_9" integer NOT NULL,
    "Soil_Type_10" integer NOT NULL,
    "Soil_Type_11" integer NOT NULL,
    "Soil_Type_12" integer NOT NULL,
    "Soil_Type_13" integer NOT NULL,
    "Soil_Type_14" integer NOT NULL,
    "Soil_Type_15" integer NOT NULL,
    "Soil_Type_16" integer NOT NULL,
    "Soil_Type_17" integer NOT NULL,
    "Soil_Type_18" integer NOT NULL,
    "Soil_Type_19" integer NOT NULL,
    "Soil_Type_20" integer NOT NULL,
    "Soil_Type_21" integer NOT NULL,
    "Soil_Type_22" integer NOT NULL,
    "Soil_Type_23" integer NOT NULL,
    "Soil_Type_24" integer NOT NULL,
    "Soil_Type_25" integer NOT NULL,
    "Soil_Type_26" integer NOT NULL,
    "Soil_Type_27" integer NOT NULL,
    "Soil_Type_28" integer NOT NULL,
    "Soil_Type_29" integer NOT NULL,
    "Soil_Type_30" integer NOT NULL,
    "Soil_Type_31" integer NOT NULL,
    "Soil_Type_32" integer NOT NULL,
    "Soil_Type_33" integer NOT NULL,
    "Soil_Type_34" integer NOT NULL,
    "Soil_Type_35" integer NOT NULL,
    "Soil_Type_36" integer NOT NULL,
    "Soil_Type_37" integer NOT NULL,
    "Soil_Type_38" integer NOT NULL,
    "Soil_Type_39" integer NOT NULL,
    "Soil_Type_40" integer NOT NULL,
    "Cover_Type" integer NOT NULL,
    split text NOT NULL
);


--
-- Name: observations; Type: TABLE; Schema: features; Owner: -
--

CREATE TABLE features.observations (
    record_id bigint NOT NULL,
    "Elevation" integer NOT NULL,
    "Aspect" integer NOT NULL,
    "Slope" integer NOT NULL,
    "Horizontal_Distance_To_Hydrology" integer NOT NULL,
    "Vertical_Distance_To_Hydrology" integer NOT NULL,
    "Horizontal_Distance_To_Roadways" integer NOT NULL,
    "Hillshade_9am" integer NOT NULL,
    "Hillshade_Noon" integer NOT NULL,
    "Hillshade_3pm" integer NOT NULL,
    "Horizontal_Distance_To_Fire_Points" integer NOT NULL,
    "Wilderness_Area_1" integer NOT NULL,
    "Wilderness_Area_2" integer NOT NULL,
    "Wilderness_Area_3" integer NOT NULL,
    "Wilderness_Area_4" integer NOT NULL,
    "Soil_Type_1" integer NOT NULL,
    "Soil_Type_2" integer NOT NULL,
    "Soil_Type_3" integer NOT NULL,
    "Soil_Type_4" integer NOT NULL,
    "Soil_Type_5" integer NOT NULL,
    "Soil_Type_6" integer NOT NULL,
    "Soil_Type_7" integer NOT NULL,
    "Soil_Type_8" integer NOT NULL,
    "Soil_Type_9" integer NOT NULL,
    "Soil_Type_10" integer NOT NULL,
    "Soil_Type_11" integer NOT NULL,
    "Soil_Type_12" integer NOT NULL,
    "Soil_Type_13" integer NOT NULL,
    "Soil_Type_14" integer NOT NULL,
    "Soil_Type_15" integer NOT NULL,
    "Soil_Type_16" integer NOT NULL,
    "Soil_Type_17" integer NOT NULL,
    "Soil_Type_18" integer NOT NULL,
    "Soil_Type_19" integer NOT NULL,
    "Soil_Type_20" integer NOT NULL,
    "Soil_Type_21" integer NOT NULL,
    "Soil_Type_22" integer NOT NULL,
    "Soil_Type_23" integer NOT NULL,
    "Soil_Type_24" integer NOT NULL,
    "Soil_Type_25" integer NOT NULL,
    "Soil_Type_26" integer NOT NULL,
    "Soil_Type_27" integer NOT NULL,
    "Soil_Type_28" integer NOT NULL,
    "Soil_Type_29" integer NOT NULL,
    "Soil_Type_30" integer NOT NULL,
    "Soil_Type_31" integer NOT NULL,
    "Soil_Type_32" integer NOT NULL,
    "Soil_Type_33" integer NOT NULL,
    "Soil_Type_34" integer NOT NULL,
    "Soil_Type_35" integer NOT NULL,
    "Soil_Type_36" integer NOT NULL,
    "Soil_Type_37" integer NOT NULL,
    "Soil_Type_38" integer NOT NULL,
    "Soil_Type_39" integer NOT NULL,
    "Soil_Type_40" integer NOT NULL,
    "Aspect_sin" double precision NOT NULL,
    "Aspect_cos" double precision NOT NULL,
    "Distance_To_Hydrology" double precision NOT NULL,
    "Hillshade_range" integer NOT NULL,
    "Cover_Type" integer NOT NULL,
    split text NOT NULL
);


--
-- Name: observations; Type: TABLE; Schema: raw; Owner: -
--

CREATE TABLE raw.observations (
    record_id bigint NOT NULL,
    "Elevation" integer NOT NULL,
    "Aspect" integer NOT NULL,
    "Slope" integer NOT NULL,
    "Horizontal_Distance_To_Hydrology" integer NOT NULL,
    "Vertical_Distance_To_Hydrology" integer NOT NULL,
    "Horizontal_Distance_To_Roadways" integer NOT NULL,
    "Hillshade_9am" integer NOT NULL,
    "Hillshade_Noon" integer NOT NULL,
    "Hillshade_3pm" integer NOT NULL,
    "Horizontal_Distance_To_Fire_Points" integer NOT NULL,
    "Wilderness_Area_1" integer NOT NULL,
    "Wilderness_Area_2" integer NOT NULL,
    "Wilderness_Area_3" integer NOT NULL,
    "Wilderness_Area_4" integer NOT NULL,
    "Soil_Type_1" integer NOT NULL,
    "Soil_Type_2" integer NOT NULL,
    "Soil_Type_3" integer NOT NULL,
    "Soil_Type_4" integer NOT NULL,
    "Soil_Type_5" integer NOT NULL,
    "Soil_Type_6" integer NOT NULL,
    "Soil_Type_7" integer NOT NULL,
    "Soil_Type_8" integer NOT NULL,
    "Soil_Type_9" integer NOT NULL,
    "Soil_Type_10" integer NOT NULL,
    "Soil_Type_11" integer NOT NULL,
    "Soil_Type_12" integer NOT NULL,
    "Soil_Type_13" integer NOT NULL,
    "Soil_Type_14" integer NOT NULL,
    "Soil_Type_15" integer NOT NULL,
    "Soil_Type_16" integer NOT NULL,
    "Soil_Type_17" integer NOT NULL,
    "Soil_Type_18" integer NOT NULL,
    "Soil_Type_19" integer NOT NULL,
    "Soil_Type_20" integer NOT NULL,
    "Soil_Type_21" integer NOT NULL,
    "Soil_Type_22" integer NOT NULL,
    "Soil_Type_23" integer NOT NULL,
    "Soil_Type_24" integer NOT NULL,
    "Soil_Type_25" integer NOT NULL,
    "Soil_Type_26" integer NOT NULL,
    "Soil_Type_27" integer NOT NULL,
    "Soil_Type_28" integer NOT NULL,
    "Soil_Type_29" integer NOT NULL,
    "Soil_Type_30" integer NOT NULL,
    "Soil_Type_31" integer NOT NULL,
    "Soil_Type_32" integer NOT NULL,
    "Soil_Type_33" integer NOT NULL,
    "Soil_Type_34" integer NOT NULL,
    "Soil_Type_35" integer NOT NULL,
    "Soil_Type_36" integer NOT NULL,
    "Soil_Type_37" integer NOT NULL,
    "Soil_Type_38" integer NOT NULL,
    "Soil_Type_39" integer NOT NULL,
    "Soil_Type_40" integer NOT NULL,
    "Cover_Type" integer NOT NULL
);


--
-- Name: observations observations_pkey; Type: CONSTRAINT; Schema: cleaned; Owner: -
--

ALTER TABLE ONLY cleaned.observations
    ADD CONSTRAINT observations_pkey PRIMARY KEY (record_id);


--
-- Name: observations observations_pkey; Type: CONSTRAINT; Schema: features; Owner: -
--

ALTER TABLE ONLY features.observations
    ADD CONSTRAINT observations_pkey PRIMARY KEY (record_id);


--
-- Name: observations observations_pkey; Type: CONSTRAINT; Schema: raw; Owner: -
--

ALTER TABLE ONLY raw.observations
    ADD CONSTRAINT observations_pkey PRIMARY KEY (record_id);


--
-- PostgreSQL database dump complete
--

\unrestrict UyYafNK0Q6nmkLPgGHEIW6ny5efBR04szwexFCnmWbmhjVJfiXOe5ZTweUQlCew

