CREATE VIEW ads.page_anomaly AS
 SELECT (payload->>'page_no')::int AS page,
        payload->>'status' AS status, (payload->>'http_status')::int AS http,
        (payload->>'row_count')::int AS received
 FROM ods.record WHERE dataset='q2_page_log' AND payload->>'status'<>'OK';
GRANT SELECT ON ads.page_anomaly TO bi_app,bi_agent,bi_etl;
