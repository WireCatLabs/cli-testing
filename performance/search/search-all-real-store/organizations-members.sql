-- The member count of every organization, as cli-core's organizationIndex reads it, led first by from_type (before)
-- and then by the links' to_id index (after). Run read-only; both print the same sum.
--   sqlite3 -readonly <store.db> < organizations-members.sql
.timer on
SELECT sum(x) FROM (SELECT (SELECT count(DISTINCT l.from_id) FROM links l WHERE l.kind = 'member-of'
  AND l.from_type = 'person' AND l.to_type = 'organization' AND l.to_id = o.id AND l.deleted_at IS NULL) AS x
  FROM organizations o WHERE o.deleted_at IS NULL);
SELECT sum(x) FROM (SELECT (SELECT count(DISTINCT l.from_id) FROM links l WHERE l.kind = 'member-of'
  AND +l.from_type = 'person' AND l.to_type = 'organization' AND l.to_id = o.id AND l.deleted_at IS NULL) AS x
  FROM organizations o WHERE o.deleted_at IS NULL);
EXPLAIN QUERY PLAN SELECT (SELECT count(DISTINCT l.from_id) FROM links l WHERE l.kind = 'member-of'
  AND l.from_type = 'person' AND l.to_type = 'organization' AND l.to_id = o.id) FROM organizations o;
EXPLAIN QUERY PLAN SELECT (SELECT count(DISTINCT l.from_id) FROM links l WHERE l.kind = 'member-of'
  AND +l.from_type = 'person' AND l.to_type = 'organization' AND l.to_id = o.id) FROM organizations o;
