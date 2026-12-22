-- Batch job: statistics per hour of day. Run in local mode.
-- Parameters: INPUT (csv exported from MongoDB) and OUTPUT (result folder)
records = LOAD '$INPUT' USING PigStorage(',')
          AS (ts:chararray, hour:int, co:double, temperature:double,
              humidity:double, benzene:double);

valid   = FILTER records BY co IS NOT NULL;
by_hour = GROUP valid BY hour;

stats = FOREACH by_hour GENERATE
            group               AS hour,
            COUNT(valid)        AS n,
            AVG(valid.co)       AS avg_co,
            MAX(valid.co)       AS max_co,
            AVG(valid.temperature) AS avg_temp;

ordered = ORDER stats BY hour;
STORE ordered INTO '$OUTPUT' USING PigStorage(',');
