SET maintenance_work_mem TO '12GB';
SET max_parallel_workers TO 60;
SET max_parallel_maintenance_workers TO 60;
CREATE EXTENSION IF NOT EXISTS btree_gin;

CREATE INDEX ON tweet_tags(id_tweets, tag text_pattern_ops);
CREATE INDEX ON tweet_tags(tag text_pattern_ops, id_tweets);
CREATE INDEX ON tweets(id_tweets, lang);
CREATE INDEX ON tweets USING GIN(to_tsvector('english',text), lang);
