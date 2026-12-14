CREATE EXTENSION vector;
REVOKE ALL ON DATABASE bi360 FROM PUBLIC;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT CONNECT ON DATABASE bi360 TO bi_app, bi_etl, bi_agent;
ALTER ROLE bi_agent SET default_transaction_read_only = on;
CREATE SCHEMA ods;
CREATE SCHEMA dwd;
CREATE SCHEMA dws;
CREATE SCHEMA ads;
CREATE SCHEMA app;
CREATE SCHEMA agent;

CREATE TABLE app.run (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  source text NOT NULL, attempt int NOT NULL,
  started timestamptz NOT NULL DEFAULT now(), finished timestamptz,
  status text NOT NULL CHECK (status IN ('running','failed','success')),
  summary jsonb NOT NULL DEFAULT '{}'
);
CREATE TABLE ods.record (
  dataset text NOT NULL, business_key text NOT NULL, payload jsonb NOT NULL,
  origin text NOT NULL, run_id bigint NOT NULL REFERENCES app.run,
  PRIMARY KEY(dataset,business_key)
);
CREATE TABLE dwd.orders (
  channel_id integer NOT NULL, external_id text NOT NULL, ordered_at timestamptz NOT NULL,
  amount numeric(14,2) NOT NULL CHECK(amount>=0), repaired boolean NOT NULL,
  PRIMARY KEY(channel_id,external_id)
);
CREATE TABLE dwd.cost (
  work_id integer PRIMARY KEY, lots integer[] NOT NULL, cost numeric(14,2) NOT NULL,
  contribution numeric(14,2) NOT NULL
);
CREATE TABLE dwd.plan (
  sku text PRIMARY KEY, method text NOT NULL, forecast jsonb NOT NULL,
  available int NOT NULL, inbound int NOT NULL, safety numeric(14,2) NOT NULL,
  coverage int NOT NULL, suggested int NOT NULL CHECK(suggested>=0), risk date
);
CREATE VIEW dws.hourly AS
 SELECT date_trunc('hour',ordered_at AT TIME ZONE 'America/Los_Angeles') AS hour,
 count(*)::int AS orders, count(*) FILTER (WHERE repaired)::int AS repaired,
 sum(amount)::numeric(16,2) AS amount,
 coalesce(sum(amount) FILTER (WHERE repaired),0)::numeric(16,2) AS recovered
 FROM dwd.orders GROUP BY 1;
CREATE VIEW ads.overview AS SELECT * FROM dws.hourly;
CREATE VIEW ads.replenishment AS SELECT * FROM dwd.plan;
CREATE VIEW ads.costs AS SELECT cost, count(*)::int AS units, sum(contribution) AS contribution FROM dwd.cost GROUP BY cost;
GRANT USAGE ON SCHEMA ods,dwd,app TO bi_etl;
GRANT SELECT,INSERT,UPDATE ON ALL TABLES IN SCHEMA ods,dwd,app TO bi_etl;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA app TO bi_etl;
GRANT USAGE ON SCHEMA ads TO bi_app,bi_agent,bi_etl;
GRANT SELECT ON ALL TABLES IN SCHEMA ads TO bi_app,bi_agent,bi_etl;
GRANT USAGE ON SCHEMA app TO bi_app;
GRANT SELECT ON app.run TO bi_app;
