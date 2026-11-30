# Statements per lane, drained.db

| lane | cold MB | cold ms | warm ms | statements |
| --- | --- | --- | --- | --- |
| messages | 5.1 | 229 | 50 | 39 |
| mail | 8.4 | 340 | 86 | 39 |
| notes | 6.0 | 114 | 29 | 36 |
| events | 2.5 | 79 | 23 | 23 |
| crm | 0.8 | 30 | 16 | 29 |
| business | 0.7 | 20 | 9 | 23 |
| meetings | 3.4 | 86 | 42 | 31 |
| tracker | 1.7 | 42 | 12 | 21 |
| people | 1.5 | 52 | 15 | 33 |
| tags | 0.7 | 26 | 11 | 23 |
| projects | 0.7 | 20 | 9 | 19 |
| organizations | 0.7 | 20 | 9 | 16 |
| memories | 0.7 | 24 | 11 | 19 |
| posts | 0.7 | 21 | 8 | 19 |

## messages

**3.39 MB cold, 133 ms cold, 17 ms warm** per search (1 runs)

```sql
WITH d(id) AS MATERIALIZED (SELECT rowid AS id FROM message_words WHERE message_words MATCH ? UNION SELECT rowid FROM message_stems WHERE message_stems MATCH ? UNION SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?) UNION SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') AND (att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?) OR att.id IN (SELECT rowid FROM transcript_stems WHERE transcript_stems MATCH ?)) UNION SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND att.id IN (SELECT rowid FROM attachment_name_words WHERE attachment_name_words MATCH ?)), f(id, rank) AS MATERIALIZED (SELECT rowid, bm25(message_stems, 1.0, 0.0) FROM message_stems WHERE message_stems MATCH ?), s(id, tier) AS MATERIALIZED (SELECT att.attachable_id, min(CASE WHEN (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') THEN 1 ELSE 4 END) FROM attachments att WHERE att.attachable_type='message' AND att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?) GROUP BY att.attachable_id UNION ALL SELECT attachable_id, 3 FROM (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='me …
```

```text
CO-ROUTINE (subquery-36)
CO-ROUTINE (subquery-37)
MATERIALIZE d
MERGE (UNION)
LEFT
MERGE (UNION)
LEFT
SCAN message_words VIRTUAL TABLE INDEX 64:M2
RIGHT
SCAN message_stems VIRTUAL TABLE INDEX 64:M2
RIGHT
MERGE (UNION)
LEFT
MERGE (UNION)
LEFT
SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 3
SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
RIGHT
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 5
SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
LIST SUBQUERY 6
SCAN transcript_stems VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
RIGHT
SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 8
SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
MATERIALIZE f
SCAN message_stems VIRTUAL TABLE INDEX 0:M2
SCAN d
SEARCH m USING COVERING INDEX messages_by_id_scope (id=?)
LIST SUBQUERY 25
SCAN message_words VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
LIST SUBQUERY 26
SCAN message_stems VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
LIST SUBQUERY 33
MERGE (UNION)
LEFT
MERGE (UNION)
LEFT
SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 27
SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
RIGHT
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 29
SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
LIST SUBQUERY 30
SCAN transcript_stems VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
RIGHT
SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 32
SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
CREATE BLOOM FILTER
CREATE BLOOM FILTER
LIST SUBQUERY 34
MATERIALIZE x
SCAN message_words VIRTUAL TABLE INDEX 0:M2
SCAN x
CREATE BLOOM FILTER
SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
SEARCH ac USING INTEGER PRIMARY KEY (rowid=?)
BLOOM FILTER ON f (id=?)
SEARCH f USING AUTOMATIC COVERING INDEX (id=?) LEFT-JOIN
LIST SUBQUERY 23
MATERIALIZE b
SCAN message_words VIRTUAL TABLE INDEX 0:M2
SCAN b
CREATE BLOOM FILTER
CORRELATED SCALAR SUBQUERY 24
MATERIALIZE s
COMPOUND QUERY
LEFT-MOST SUBQUERY
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 11
SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
UNION ALL
SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 13
SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
UNION ALL
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 16
SCAN transcript_stems VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
UNION ALL
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
BLOOM FILTER ON s (id=?)
SEARCH s USING AUTOMATIC COVERING INDEX (id=?)
LIST SUBQUERY 23
SCAN b
CREATE BLOOM FILTER
CORRELATED SCALAR SUBQUERY 24
BLOOM FILTER ON s (id=?)
SEARCH s USING AUTOMATIC COVERING INDEX (id=?)
USE TEMP B-TREE FOR ORDER BY
SCAN (subquery-37)
REUSE LIST SUBQUERY 23
CORRELATED SCALAR SUBQUERY 24
SEARCH s
REUSE LIST SUBQUERY 23
CORRELATED SCALAR SUBQUERY 24
SEARCH s
USE TEMP B-TREE FOR ORDER BY
SCAN (subquery-36)
USE TEMP B-TREE FOR ORDER BY
```

**0.48 MB cold, 19 ms cold, 0 ms warm** per search (1 runs)

```sql
SELECT c.external_id AS chat, c.last_message_at AS newest, (SELECT max(m.sent_at) FROM messages m WHERE m.chat_id = c.id AND m.deleted_at IS NULL) AS held, (SELECT count(*) FROM sync_ranges r WHERE r.chat_id = c.id) AS stretches, EXISTS (SELECT 1 FROM sync_cursors s WHERE s.account_id = c.account_id AND s.key = 'history_start:' || c.external_id AND NOT EXISTS (SELECT 1 FROM sync_ranges r WHERE r.chat_id = c.id AND r.from_key < CAST(s.value AS INTEGER))) AS start, (SELECT s.updated_at FROM sync_cursors s WHERE s.account_id = c.account_id AND s.key = 'fetched:' || c.external_id) AS fetched FROM chats c WHERE c.account_id = ? AND c.external_id IN (SELECT value FROM json_each(?))
```

```text
SEARCH c USING INDEX sqlite_autoindex_chats_1 (account_id=? AND external_id=?)
LIST SUBQUERY 6
SCAN json_each VIRTUAL TABLE INDEX 1:
CORRELATED SCALAR SUBQUERY 1
SEARCH m USING INDEX messages_by_time (chat_id=?)
CORRELATED SCALAR SUBQUERY 2
SEARCH r USING COVERING INDEX sqlite_autoindex_sync_ranges_1 (chat_id=?)
CORRELATED SCALAR SUBQUERY 4
SEARCH s USING INDEX sqlite_autoindex_sync_cursors_1 (account_id=? AND key=?)
CORRELATED SCALAR SUBQUERY 3
SEARCH r USING COVERING INDEX sqlite_autoindex_sync_ranges_1 (chat_id=? AND from_key<?)
CORRELATED SCALAR SUBQUERY 5
SEARCH s USING INDEX sqlite_autoindex_sync_cursors_1 (account_id=? AND key=?)
```

**0.27 MB cold, 14 ms cold, 2 ms warm** per search (1 runs)

```sql
WITH d(id) AS MATERIALIZED (SELECT value FROM json_each(?)), f(id, rank) AS MATERIALIZED (SELECT rowid, bm25(message_stems, 1.0, 0.0) FROM message_stems WHERE message_stems MATCH ?), s(id, tier) AS MATERIALIZED (SELECT att.attachable_id, min(CASE WHEN (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') THEN 1 ELSE 4 END) FROM attachments att WHERE att.attachable_type='message' AND att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?) GROUP BY att.attachable_id UNION ALL SELECT attachable_id, 3 FROM (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND att.id IN (SELECT rowid FROM attachment_name_words WHERE attachment_name_words MATCH ?)) UNION ALL SELECT attachable_id, 2 FROM (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') AND (att.id IN (SELECT rowid FROM transcript_stems WHERE transcript_stems MATCH ?))) UNION ALL SELECT attachable_id, 5 FROM (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') AND 0)), x(id) AS MATERIALIZED (SELECT rowid FROM message_words WHERE message_words MATCH ?), b(id) AS MATERIALIZED (SELECT rowid FROM message_words WH …
```

```text
MATERIALIZE d
SCAN json_each VIRTUAL TABLE INDEX 1:
MATERIALIZE f
SCAN message_stems VIRTUAL TABLE INDEX 0:M2
SCAN d
SEARCH m USING INTEGER PRIMARY KEY (rowid=?)
LIST SUBQUERY 15
SCAN message_words VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
LIST SUBQUERY 16
SCAN message_stems VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
LIST SUBQUERY 23
MERGE (UNION)
LEFT
MERGE (UNION)
LEFT
SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 17
SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
RIGHT
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 19
SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
LIST SUBQUERY 20
SCAN transcript_stems VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
RIGHT
SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 22
SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
CREATE BLOOM FILTER
CREATE BLOOM FILTER
LIST SUBQUERY 24
MATERIALIZE x
SCAN message_words VIRTUAL TABLE INDEX 0:M2
SCAN x
CREATE BLOOM FILTER
SEARCH ac USING INTEGER PRIMARY KEY (rowid=?)
SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
BLOOM FILTER ON f (id=?)
SEARCH f USING AUTOMATIC COVERING INDEX (id=?) LEFT-JOIN
LIST SUBQUERY 25
MATERIALIZE b
SCAN message_words VIRTUAL TABLE INDEX 0:M2
SCAN b
CREATE BLOOM FILTER
CORRELATED SCALAR SUBQUERY 26
MATERIALIZE s
COMPOUND QUERY
LEFT-MOST SUBQUERY
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 3
SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
UNION ALL
SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 5
SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
UNION ALL
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 8
SCAN transcript_stems VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
UNION ALL
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
BLOOM FILTER ON s (id=?)
SEARCH s USING AUTOMATIC COVERING INDEX (id=?)
USE TEMP B-TREE FOR ORDER BY
```

## mail

**3.43 MB cold, 99 ms cold, 3 ms warm** per search (1 runs)

```sql
SELECT b.id, b.subject, coalesce(b.sent_at, b.received_at, b.created_at) AS at FROM email_subjects_fts f JOIN emails b ON b.id = f.rowid WHERE email_subjects_fts MATCH ? AND b.deleted_at IS NULL ORDER BY at DESC, id DESC LIMIT 1000
```

```text
SCAN f VIRTUAL TABLE INDEX 0:M1
SEARCH b USING INTEGER PRIMARY KEY (rowid=?)
USE TEMP B-TREE FOR ORDER BY
```

**3.11 MB cold, 137 ms cold, 28 ms warm** per search (1 runs)

```sql
WITH d(id) AS MATERIALIZED (SELECT rowid AS id FROM email_words WHERE email_words MATCH ? UNION SELECT rowid FROM email_stems WHERE email_stems MATCH ? UNION SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='email' AND att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?) UNION SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='email' AND (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') AND (att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?)) UNION SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='email' AND att.id IN (SELECT rowid FROM attachment_name_words WHERE attachment_name_words MATCH ?)), f(id, rank) AS MATERIALIZED (SELECT rowid, bm25(email_stems, 1.0, 0.0) FROM email_stems WHERE email_stems MATCH ?), s(id, tier) AS MATERIALIZED (SELECT att.attachable_id, min(CASE WHEN (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') THEN 1 ELSE 4 END) FROM attachments att WHERE att.attachable_type='email' AND att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?) GROUP BY att.attachable_id UNION ALL SELECT attachable_id, 3 FROM (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='email' AND att.id IN (SELECT rowid FROM attachment_name_words WHERE attachment_name_words MATCH ?)) UNION …
```

```text
CO-ROUTINE (subquery-35)
CO-ROUTINE (subquery-36)
MATERIALIZE d
MERGE (UNION)
LEFT
MERGE (UNION)
LEFT
SCAN email_words VIRTUAL TABLE INDEX 64:M2
RIGHT
SCAN email_stems VIRTUAL TABLE INDEX 64:M2
RIGHT
MERGE (UNION)
LEFT
MERGE (UNION)
LEFT
SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 3
SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
RIGHT
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 5
SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
RIGHT
SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 7
SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
MATERIALIZE f
SCAN email_stems VIRTUAL TABLE INDEX 0:M2
SCAN d
SEARCH emails USING COVERING INDEX emails_by_id_scope (id=?)
LIST SUBQUERY 25
SCAN email_words VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
LIST SUBQUERY 26
SCAN email_stems VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
LIST SUBQUERY 32
MERGE (UNION)
LEFT
MERGE (UNION)
LEFT
SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 27
SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
RIGHT
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 29
SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
RIGHT
SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 31
SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
CREATE BLOOM FILTER
CREATE BLOOM FILTER
LIST SUBQUERY 33
MATERIALIZE x
SCAN email_words VIRTUAL TABLE INDEX 0:M2
SCAN x
CREATE BLOOM FILTER
SEARCH email_threads USING INTEGER PRIMARY KEY (rowid=?)
SEARCH ac USING INTEGER PRIMARY KEY (rowid=?)
BLOOM FILTER ON f (id=?)
SEARCH f USING AUTOMATIC COVERING INDEX (id=?) LEFT-JOIN
LIST SUBQUERY 21
MATERIALIZE b
SCAN email_words VIRTUAL TABLE INDEX 0:M2
SCAN b
CREATE BLOOM FILTER
CORRELATED SCALAR SUBQUERY 22
MATERIALIZE s
COMPOUND QUERY
LEFT-MOST SUBQUERY
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 10
SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
UNION ALL
SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 12
SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
UNION ALL
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
UNION ALL
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
BLOOM FILTER ON s (id=?)
SEARCH s USING AUTOMATIC COVERING INDEX (id=?)
LIST SUBQUERY 21
SCAN b
CREATE BLOOM FILTER
CORRELATED SCALAR SUBQUERY 22
BLOOM FILTER ON s (id=?)
SEARCH s USING AUTOMATIC COVERING INDEX (id=?)
USE TEMP B-TREE FOR ORDER BY
SCAN (subquery-36)
REUSE LIST SUBQUERY 21
CORRELATED SCALAR SUBQUERY 22
SEARCH s
REUSE LIST SUBQUERY 21
CORRELATED SCALAR SUBQUERY 22
SEARCH s
USE TEMP B-TREE FOR ORDER BY
SCAN (subquery-35)
USE TEMP B-TREE FOR ORDER BY
```

**0.70 MB cold, 22 ms cold, 2 ms warm** per search (1 runs)

```sql
SELECT e.id FROM emails e JOIN accounts a ON a.id = e.account_id WHERE e.id IN (SELECT value FROM json_each(?)) AND e.deleted_at IS NULL AND ((a.provider = ? AND a.external_id = ?))
```

```text
SEARCH a USING COVERING INDEX sqlite_autoindex_accounts_1 (provider=? AND external_id=?)
SEARCH e USING INDEX emails_by_time (account_id=?)
LIST SUBQUERY 1
SCAN json_each VIRTUAL TABLE INDEX 1:
CREATE BLOOM FILTER
```

**0.26 MB cold, 10 ms cold, 3 ms warm** per search (1 runs)

```sql
WITH d(id) AS MATERIALIZED (SELECT value FROM json_each(?)), f(id, rank) AS MATERIALIZED (SELECT rowid, bm25(email_stems, 1.0, 0.0) FROM email_stems WHERE email_stems MATCH ?), s(id, tier) AS MATERIALIZED (SELECT att.attachable_id, min(CASE WHEN (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') THEN 1 ELSE 4 END) FROM attachments att WHERE att.attachable_type='email' AND att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?) GROUP BY att.attachable_id UNION ALL SELECT attachable_id, 3 FROM (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='email' AND att.id IN (SELECT rowid FROM attachment_name_words WHERE attachment_name_words MATCH ?)) UNION ALL SELECT attachable_id, 2 FROM (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='email' AND (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') AND 0) UNION ALL SELECT attachable_id, 5 FROM (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='email' AND (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') AND 0)), x(id) AS MATERIALIZED (SELECT rowid FROM email_words WHERE email_words MATCH ?), b(id) AS MATERIALIZED (SELECT rowid FROM email_words WHERE email_words MATCH ?) SELECT m.id AS id, f.rank AS relevance FROM d CROSS JOIN (SELECT id, acco …
```

```text
MATERIALIZE d
SCAN json_each VIRTUAL TABLE INDEX 1:
MATERIALIZE f
SCAN email_stems VIRTUAL TABLE INDEX 0:M2
SCAN d
SEARCH emails USING INTEGER PRIMARY KEY (rowid=?)
LIST SUBQUERY 16
SCAN email_words VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
LIST SUBQUERY 17
SCAN email_stems VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
LIST SUBQUERY 23
MERGE (UNION)
LEFT
MERGE (UNION)
LEFT
SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 18
SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
RIGHT
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 20
SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
RIGHT
SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 22
SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
CREATE BLOOM FILTER
CREATE BLOOM FILTER
LIST SUBQUERY 24
MATERIALIZE x
SCAN email_words VIRTUAL TABLE INDEX 0:M2
SCAN x
CREATE BLOOM FILTER
SEARCH ac USING INTEGER PRIMARY KEY (rowid=?)
SEARCH email_threads USING INTEGER PRIMARY KEY (rowid=?)
BLOOM FILTER ON f (id=?)
SEARCH f USING AUTOMATIC COVERING INDEX (id=?) LEFT-JOIN
LIST SUBQUERY 25
MATERIALIZE b
SCAN email_words VIRTUAL TABLE INDEX 0:M2
SCAN b
CREATE BLOOM FILTER
CORRELATED SCALAR SUBQUERY 26
MATERIALIZE s
COMPOUND QUERY
LEFT-MOST SUBQUERY
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 3
SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
UNION ALL
SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
LIST SUBQUERY 5
SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
CREATE BLOOM FILTER
UNION ALL
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
UNION ALL
SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
BLOOM FILTER ON s (id=?)
SEARCH s USING AUTOMATIC COVERING INDEX (id=?)
USE TEMP B-TREE FOR ORDER BY
```

## notes

**3.82 MB cold, 46 ms cold, 3 ms warm** per search (1 runs)

```sql
WITH f(id, rank) AS MATERIALIZED (SELECT rowid, bm25(document_stems, 1.0, 0.0) FROM document_stems WHERE document_stems MATCH ?), x(id) AS MATERIALIZED (SELECT rowid FROM document_words WHERE document_words MATCH ?), b(id) AS MATERIALIZED (SELECT rowid FROM document_words WHERE document_words MATCH ?) SELECT n.id, n.at, f.rank AS relevance, n.id IN (SELECT id FROM x) AS exact, n.id IN (SELECT id FROM b) AS begins FROM (SELECT n.id, n.account_id AS folder_id, n.external_id AS path, n.title, coalesce(n.body, '') AS text, n.metadata, coalesce(coalesce((SELECT f.external_updated_at FROM files f JOIN documents d ON d.id = f.document_id WHERE f.document_id = n.id ORDER BY f.deleted_at IS NOT NULL, f.id IS NOT d.pinned_file_id, coalesce(f.external_updated_at, f.updated_at) DESC, f.id DESC LIMIT 1),n.external_updated_at,round(unixepoch(CASE WHEN (CASE WHEN json_valid(n.front_matter) THEN json_extract(n.front_matter,'$.source') IN ('google-drive', 'linear') ELSE 0 END) THEN CASE WHEN json_type(n.front_matter,'$.modifiedAt')='text' THEN json_extract(n.front_matter,'$.modifiedAt') END END,'subsec')*1000)),n.updated_at) AS at, n.deleted_at, n.kind FROM documents n) n LEFT JOIN f ON f.id = n.id WHERE ((n.deleted_at IS NULL AND n.kind <> 'folder' AND coalesce(json_extract(n.metadata, '$.catalog.active'), 1)=1) AND (n.id IN (SELECT rowid FROM document_words WHERE document_words MATCH ?) OR n.id IN (SELECT rowid FROM document_stems WHERE document_stems MATCH ?))) ORDER BY exact DESC, n.id IN …
```

```text
MATERIALIZE f
SCAN document_stems VIRTUAL TABLE INDEX 0:M2
MULTI-INDEX OR
INDEX 1
LIST SUBQUERY 8
SCAN document_words VIRTUAL TABLE INDEX 0:M2
SEARCH n USING INTEGER PRIMARY KEY (rowid=?)
INDEX 2
LIST SUBQUERY 9
SCAN document_stems VIRTUAL TABLE INDEX 0:M2
SEARCH n USING INTEGER PRIMARY KEY (rowid=?)
LIST SUBQUERY 8
SCAN document_words VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
LIST SUBQUERY 9
SCAN document_stems VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
BLOOM FILTER ON f (id=?)
SEARCH f USING AUTOMATIC COVERING INDEX (id=?) LEFT-JOIN
LIST SUBQUERY 4
MATERIALIZE x
SCAN document_words VIRTUAL TABLE INDEX 0:M2
SCAN x
CREATE BLOOM FILTER
LIST SUBQUERY 10
MATERIALIZE b
SCAN document_words VIRTUAL TABLE INDEX 0:M2
SCAN b
CREATE BLOOM FILTER
CORRELATED SCALAR SUBQUERY 6
SEARCH d USING INTEGER PRIMARY KEY (rowid=?)
SEARCH f USING INDEX files_by_document_id (document_id=?)
USE TEMP B-TREE FOR ORDER BY
LIST SUBQUERY 5
SCAN b
CREATE BLOOM FILTER
USE TEMP B-TREE FOR ORDER BY
```

**0.64 MB cold, 9 ms cold, 1 ms warm** per search (1 runs)

```sql
WITH f(id, rank) AS MATERIALIZED (SELECT rowid, bm25(note_stems, 1.0, 0.0) FROM note_stems WHERE note_stems MATCH ?), x(id) AS MATERIALIZED (SELECT rowid FROM note_words WHERE note_words MATCH ?), b(id) AS MATERIALIZED (SELECT rowid FROM note_words WHERE note_words MATCH ?) SELECT n.id, n.at, f.rank AS relevance, n.id IN (SELECT id FROM x) AS exact, n.id IN (SELECT id FROM b) AS begins FROM (SELECT id, NULL AS folder_id, NULL AS path, title, body AS text, NULL AS metadata, updated_at AS at, deleted_at FROM notes) n LEFT JOIN f ON f.id = n.id WHERE ((n.deleted_at IS NULL) AND (n.id IN (SELECT rowid FROM note_words WHERE note_words MATCH ?) OR n.id IN (SELECT rowid FROM note_stems WHERE note_stems MATCH ?))) ORDER BY exact DESC, n.id IN (SELECT id FROM b) DESC, f.rank IS NULL, f.rank, n.at DESC, n.id LIMIT ?
```

```text
MATERIALIZE f
SCAN note_stems VIRTUAL TABLE INDEX 0:M2
MULTI-INDEX OR
INDEX 1
LIST SUBQUERY 7
SCAN note_words VIRTUAL TABLE INDEX 0:M2
SEARCH notes USING INTEGER PRIMARY KEY (rowid=?)
INDEX 2
LIST SUBQUERY 8
SCAN note_stems VIRTUAL TABLE INDEX 0:M2
SEARCH notes USING INTEGER PRIMARY KEY (rowid=?)
LIST SUBQUERY 7
SCAN note_words VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
LIST SUBQUERY 8
SCAN note_stems VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
BLOOM FILTER ON f (id=?)
SEARCH f USING AUTOMATIC COVERING INDEX (id=?) LEFT-JOIN
LIST SUBQUERY 4
MATERIALIZE x
SCAN note_words VIRTUAL TABLE INDEX 0:M2
SCAN x
CREATE BLOOM FILTER
LIST SUBQUERY 9
MATERIALIZE b
SCAN note_words VIRTUAL TABLE INDEX 0:M2
SCAN b
CREATE BLOOM FILTER
LIST SUBQUERY 5
SCAN b
CREATE BLOOM FILTER
USE TEMP B-TREE FOR ORDER BY
```

**0.53 MB cold, 15 ms cold, 0 ms warm** per search (1 runs)

```sql
SELECT b.id, b.title, b.file_name, NULL AS file, coalesce(b.external_updated_at, b.updated_at) AS at FROM document_titles_fts f JOIN documents b ON b.id = f.rowid WHERE document_titles_fts MATCH ? AND b.deleted_at IS NULL UNION ALL SELECT d.id, d.title, d.file_name, f.name AS file, coalesce(d.external_updated_at, d.updated_at) AS at FROM file_names_fts x JOIN files f ON f.id = x.rowid JOIN documents d ON d.id = f.document_id WHERE file_names_fts MATCH ? AND f.deleted_at IS NULL AND d.deleted_at IS NULL ORDER BY at DESC, id DESC LIMIT 1000
```

```text
MERGE (UNION ALL)
LEFT
SCAN f VIRTUAL TABLE INDEX 0:M2
SEARCH b USING INTEGER PRIMARY KEY (rowid=?)
USE TEMP B-TREE FOR ORDER BY
RIGHT
SCAN x VIRTUAL TABLE INDEX 0:M1
SEARCH f USING INTEGER PRIMARY KEY (rowid=?)
SEARCH d USING INTEGER PRIMARY KEY (rowid=?)
USE TEMP B-TREE FOR ORDER BY
```

## events

**1.19 MB cold, 27 ms cold, 1 ms warm** per search (1 runs)

```sql
SELECT b.id, b.title, b.starts_at AS at FROM event_titles_fts f JOIN events b ON b.id = f.rowid WHERE event_titles_fts MATCH ? AND b.deleted_at IS NULL AND EXISTS (SELECT 1 FROM calendar_entries ce JOIN calendars c ON c.id = ce.calendar_id WHERE ce.event_id = b.id AND c.account_id IN (SELECT CAST(value AS INTEGER) FROM json_each(?))) ORDER BY at DESC, id DESC LIMIT 1000
```

```text
SCAN f VIRTUAL TABLE INDEX 0:M1
SEARCH b USING INTEGER PRIMARY KEY (rowid=?)
CORRELATED SCALAR SUBQUERY 2
SEARCH ce USING INDEX calendar_entries_by_event_id (event_id=?)
SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
LIST SUBQUERY 1
SCAN json_each VIRTUAL TABLE INDEX 1:
CREATE BLOOM FILTER
USE TEMP B-TREE FOR ORDER BY
```

**0.58 MB cold, 14 ms cold, 2 ms warm** per search (1 runs)

```sql
WITH f(id, rank) AS MATERIALIZED (SELECT rowid, bm25(event_stems, 1.0, 0.0) FROM event_stems WHERE event_stems MATCH ?), x(id) AS MATERIALIZED (SELECT rowid FROM event_words WHERE event_words MATCH ?), b(id) AS MATERIALIZED (SELECT rowid FROM event_words WHERE event_words MATCH ?) SELECT n.id, n.at, f.rank AS relevance, n.id IN (SELECT id FROM x) AS exact, n.id IN (SELECT id FROM b) AS begins FROM (SELECT e.id, NULL AS folder_id, NULL AS path, e.title, trim(coalesce(e.description, '') || ' ' || coalesce(e.location, '') || ' ' || coalesce((SELECT group_concat(p.name, ' ') FROM calendar_entries ce JOIN calendar_entry_participants p ON p.entry_id = ce.id WHERE ce.event_id = e.id AND ce.deleted_at IS NULL AND p.resource = 0 AND p.name IS NOT NULL), '')) AS text, NULL AS metadata, e.starts_at AS at, e.deleted_at, (e.deleted_at IS NULL AND coalesce(e.status, '') <> 'cancelled' AND (NOT EXISTS (SELECT 1 FROM calendar_entries ce WHERE ce.event_id = e.id) OR EXISTS (SELECT 1 FROM calendar_entries ce WHERE ce.event_id = e.id AND (ce.event_type IS NULL OR ce.event_type NOT IN ('working-location', 'focus', 'out-of-office', 'birthday')) AND NOT (coalesce(ce.visibility, '') IN ('private', 'confidential') AND trim(coalesce(ce.title, '')) = '' AND trim(coalesce(ce.description, '')) = '' AND trim(coalesce(ce.location, '')) = '') AND (ce.deleted_at IS NULL OR NOT EXISTS (SELECT 1 FROM calendar_entries l WHERE l.event_id = e.id AND l.deleted_at IS NULL))))) AS live FROM events e) n LEFT JOIN f  …
```

```text
MATERIALIZE f
SCAN event_stems VIRTUAL TABLE INDEX 0:M2
MULTI-INDEX OR
INDEX 1
LIST SUBQUERY 14
SCAN event_words VIRTUAL TABLE INDEX 0:M2
SEARCH e USING INTEGER PRIMARY KEY (rowid=?)
INDEX 2
LIST SUBQUERY 15
SCAN event_stems VIRTUAL TABLE INDEX 0:M2
SEARCH e USING INTEGER PRIMARY KEY (rowid=?)
LIST SUBQUERY 14
SCAN event_words VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
LIST SUBQUERY 15
SCAN event_stems VIRTUAL TABLE INDEX 0:M2
CREATE BLOOM FILTER
CORRELATED SCALAR SUBQUERY 7
SEARCH ce USING COVERING INDEX calendar_entries_by_event_id (event_id=?)
CORRELATED SCALAR SUBQUERY 9
SEARCH ce USING INDEX calendar_entries_by_event_id (event_id=?)
CORRELATED SCALAR SUBQUERY 8
SEARCH l USING INDEX calendar_entries_by_event_id (event_id=?)
CORRELATED SCALAR SUBQUERY 13
SEARCH ce USING INDEX calendar_entries_by_event_id (event_id=?)
CORRELATED SCALAR SUBQUERY 12
SEARCH l USING INDEX calendar_entries_by_event_id (event_id=?)
SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
LIST SUBQUERY 11
SCAN json_each VIRTUAL TABLE INDEX 1:
CREATE BLOOM FILTER
BLOOM FILTER ON f (id=?)
SEARCH f USING AUTOMATIC COVERING INDEX (id=?) LEFT-JOIN
LIST SUBQUERY 4
MATERIALIZE x
SCAN event_words VIRTUAL TABLE INDEX 0:M2
SCAN x
CREATE BLOOM FILTER
LIST SUBQUERY 16
MATERIALIZE b
SCAN event_words VIRTUAL TABLE INDEX 0:M2
SCAN b
CREATE BLOOM FILTER
LIST SUBQUERY 5
SCAN b
CREATE BLOOM FILTER
USE TEMP B-TREE FOR ORDER BY
```

## crm

No statement read 0.2 MB or took 5 ms warm.

## business

No statement read 0.2 MB or took 5 ms warm.

## meetings

**1.70 MB cold, 16 ms cold, 2 ms warm** per search (1 runs)

```sql
WITH matches AS (SELECT rid,min(tier) AS tier FROM (SELECT rowid AS rid,0 AS tier FROM meeting_words WHERE meeting_words MATCH ? UNION SELECT rowid,1 FROM meeting_stems WHERE meeting_stems MATCH ? AND rowid<=?) GROUP BY rid), matching AS (SELECT rid,tier FROM matches h WHERE NOT EXISTS(SELECT 1 FROM meeting_index_pending p WHERE p.id=h.rid/4 AND p.indexable_type=CASE h.rid%4 WHEN 1 THEN 'meeting_transcript_row' WHEN 2 THEN 'meeting_chat_message' ELSE 'meeting_summary' END)), selected AS (SELECT m.id,coalesce(m.started_at,0) AS started FROM meetings m WHERE m.account_id=? AND m.deleted_at IS NULL), hits AS ( SELECT h.tier,m.started,m.id AS meeting_id,0 AS kind,r.id,r.start_ms,coalesce(length(CAST(r.text AS BLOB)),0)+coalesce(length(CAST(r.speaker_name AS BLOB)),0) AS bytes,t.id AS transcript_id,r.position,t.language,(SELECT count(*) FROM meeting_transcript_rows n WHERE n.meeting_transcript_id=t.id) AS lines_total,r.speaker_name AS speaker FROM matching h JOIN meeting_transcript_rows r ON h.rid%4=1 AND r.id=h.rid/4 JOIN meeting_transcripts t ON t.id=r.meeting_transcript_id AND t.superseded_at IS NULL AND t.deleted_at IS NULL JOIN selected m ON m.id=t.meeting_id UNION ALL SELECT h.tier,m.started,m.id,1,c.id,NULL,coalesce(length(CAST(c.text AS BLOB)),0),NULL,NULL,NULL,NULL,NULL FROM matching h JOIN meeting_chat_messages c ON h.rid%4=2 AND c.id=h.rid/4 JOIN selected m ON m.id=c.meeting_id UNION ALL SELECT h.tier,m.started,m.id,2,s.id,NULL,coalesce(length(CAST(s.title AS BLOB)),0)+ …
```

```text
CO-ROUTINE hits
COMPOUND QUERY
LEFT-MOST SUBQUERY
MATERIALIZE matches
CO-ROUTINE (subquery-2)
MERGE (UNION)
LEFT
SCAN meeting_words VIRTUAL TABLE INDEX 64:M2
RIGHT
SCAN meeting_stems VIRTUAL TABLE INDEX 64:M2<
SCAN (subquery-2)
SCAN h
CORRELATED SCALAR SUBQUERY 4
SEARCH p USING COVERING INDEX sqlite_autoindex_meeting_index_pending_1 (indexable_type=? AND id=?)
SEARCH r USING INTEGER PRIMARY KEY (rowid=?)
SEARCH t USING INTEGER PRIMARY KEY (rowid=?)
SEARCH m USING INTEGER PRIMARY KEY (rowid=?)
CORRELATED SCALAR SUBQUERY 7
SEARCH n USING COVERING INDEX sqlite_autoindex_meeting_transcript_rows_1 (meeting_transcript_id=?)
UNION ALL
SCAN h
CORRELATED SCALAR SUBQUERY 4
SEARCH p USING COVERING INDEX sqlite_autoindex_meeting_index_pending_1 (indexable_type=? AND id=?)
SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
SEARCH m USING INTEGER PRIMARY KEY (rowid=?)
UNION ALL
SCAN h
CORRELATED SCALAR SUBQUERY 4
SEARCH p USING COVERING INDEX sqlite_autoindex_meeting_index_pending_1 (indexable_type=? AND id=?)
SEARCH s USING INTEGER PRIMARY KEY (rowid=?)
SEARCH m USING INTEGER PRIMARY KEY (rowid=?)
UNION ALL
CO-ROUTINE x
COMPOUND QUERY
LEFT-MOST SUBQUERY
SCAN j VIRTUAL TABLE INDEX 1:
UNION ALL
SCAN j VIRTUAL TABLE INDEX 1:
SEARCH l USING COVERING INDEX identity_links_by_person_id (person_id=?)
SEARCH p USING INDEX meeting_participants_by_identity_id (identity_id=?)
USE TEMP B-TREE FOR DISTINCT
SCAN x
SEARCH m USING INTEGER PRIMARY KEY (rowid=?)
USE TEMP B-TREE FOR GROUP BY
SCAN h
SEARCH m USING INTEGER PRIMARY KEY (rowid=?)
SEARCH s USING INTEGER PRIMARY KEY (rowid=?) LEFT-JOIN
USE TEMP B-TREE FOR ORDER BY
```

**0.84 MB cold, 26 ms cold, 15 ms warm** per search (1 runs)

```sql
SELECT term,doc FROM meeting_words_vocab WHERE col='normalized_text'
```

```text
SCAN meeting_words_vocab VIRTUAL TABLE INDEX 7:
```

## tracker

**0.81 MB cold, 16 ms cold, 0 ms warm** per search (1 runs)

```sql
SELECT t.id FROM tracker_items t JOIN (SELECT rowid, rank FROM tracker_item_words WHERE tracker_item_words MATCH ?) w ON w.rowid = t.id WHERE t.deleted_at IS NULL AND t.account_id IN (?) AND t.kind IN (?, ?, ?) ORDER BY w.rank, t.source_updated_at DESC, t.id DESC LIMIT ?
```

```text
SCAN tracker_item_words VIRTUAL TABLE INDEX 0:M1
SEARCH t USING INTEGER PRIMARY KEY (rowid=?)
USE TEMP B-TREE FOR ORDER BY
```

## people

**0.54 MB cold, 21 ms cold, 3 ms warm** per search (1 runs)

```sql
WITH only(id) AS (SELECT value FROM json_each(?)) SELECT DISTINCT person, tie FROM (SELECT l.person_id AS person, 'chat' AS tie FROM identity_links l WHERE (l.identity_id IN (SELECT m.identity_id FROM chats c JOIN chat_members m ON m.chat_id = c.id WHERE c.kind = 'dialog' AND (EXISTS (SELECT 1 FROM messages o WHERE o.chat_id = c.id AND o.outgoing = 1) OR NOT EXISTS (SELECT 1 FROM messages i WHERE i.chat_id = c.id AND i.outgoing IS NOT 1))) OR EXISTS (SELECT 1 FROM messages s JOIN chats c ON c.id = s.chat_id WHERE s.sender_identity_id = l.identity_id AND s.outgoing IS NOT 1 AND c.kind = 'dialog' AND (EXISTS (SELECT 1 FROM messages o WHERE o.chat_id = c.id AND o.outgoing = 1) OR NOT EXISTS (SELECT 1 FROM messages i WHERE i.chat_id = c.id AND i.outgoing IS NOT 1)))) AND l.person_id IN (SELECT id FROM only) UNION ALL SELECT l.person_id AS person, 'small-group' AS tie FROM identity_links l WHERE (l.identity_id IN (SELECT m.identity_id FROM chats c JOIN chat_members m ON m.chat_id = c.id WHERE c.kind = 'group' AND coalesce(c.participants_count, (SELECT mc.listed_count FROM member_counts mc WHERE mc.chat_id = c.id ORDER BY mc.date DESC LIMIT 1)) <= 10) OR EXISTS (SELECT 1 FROM messages s JOIN chats c ON c.id = s.chat_id WHERE s.sender_identity_id = l.identity_id AND s.outgoing IS NOT 1 AND c.kind = 'group' AND coalesce(c.participants_count, (SELECT mc.listed_count FROM member_counts mc WHERE mc.chat_id = c.id ORDER BY mc.date DESC LIMIT 1)) <= 10)) AND l.person_id IN (SELECT id FROM …
```

```text
CO-ROUTINE (subquery-46)
COMPOUND QUERY
LEFT-MOST SUBQUERY
SEARCH l USING COVERING INDEX identity_links_by_person_id (person_id=?)
LIST SUBQUERY 8
SCAN json_each VIRTUAL TABLE INDEX 1:
LIST SUBQUERY 47
SCAN json_each VIRTUAL TABLE INDEX 1:
CREATE BLOOM FILTER
LIST SUBQUERY 4
SCAN c
CORRELATED SCALAR SUBQUERY 2
SEARCH o USING COVERING INDEX messages_by_chat_id_outgoing_sender_identity_id (chat_id=? AND outgoing=?)
CORRELATED SCALAR SUBQUERY 3
SEARCH i USING COVERING INDEX messages_by_chat_id_outgoing_sender_identity_id (chat_id=?)
SEARCH m USING COVERING INDEX sqlite_autoindex_chat_members_1 (chat_id=?)
CREATE BLOOM FILTER
CORRELATED SCALAR SUBQUERY 7
SEARCH s USING COVERING INDEX messages_by_sender_identity_id_outgoing_chat_id (sender_identity_id=?)
SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
CORRELATED SCALAR SUBQUERY 5
SEARCH o USING COVERING INDEX messages_by_chat_id_outgoing_sender_identity_id (chat_id=? AND outgoing=?)
CORRELATED SCALAR SUBQUERY 6
SEARCH i USING COVERING INDEX messages_by_chat_id_outgoing_sender_identity_id (chat_id=?)
UNION ALL
SEARCH l USING COVERING INDEX identity_links_by_person_id (person_id=?)
LIST SUBQUERY 14
SCAN json_each VIRTUAL TABLE INDEX 1:
LIST SUBQUERY 47
SCAN json_each VIRTUAL TABLE INDEX 1:
CREATE BLOOM FILTER
LIST SUBQUERY 11
SCAN c
CORRELATED SCALAR SUBQUERY 10
SEARCH mc USING INDEX sqlite_autoindex_member_counts_1 (chat_id=?)
SEARCH m USING COVERING INDEX sqlite_autoindex_chat_members_1 (chat_id=?)
CREATE BLOOM FILTER
CORRELATED SCALAR SUBQUERY 13
SEARCH s USING COVERING INDEX messages_by_sender_identity_id_outgoing_chat_id (sender_identity_id=?)
SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
CORRELATED SCALAR SUBQUERY 12
SEARCH mc USING INDEX sqlite_autoindex_member_counts_1 (chat_id=?)
UNION ALL
SEARCH l USING INTEGER PRIMARY KEY (rowid=?)
LIST SUBQUERY 16
SCAN r
SEARCH e USING INTEGER PRIMARY KEY (rowid=?)
LIST SUBQUERY 17
SCAN json_each VIRTUAL TABLE INDEX 1:
CREATE BLOOM FILTER
LIST SUBQUERY 47
SCAN json_each VIRTUAL TABLE INDEX 1:
CREATE BLOOM FILTER
UNION ALL
SEARCH l USING INTEGER PRIMARY KEY (rowid=?)
LIST SUBQUERY 20
COMPOUND QUERY
LEFT-MOST SUBQUERY
SCAN meeting_participants USING COVERING INDEX meeting_participants_by_identity_id
UNION ALL
SCAN calendar_entry_participants
LIST SUBQUERY 21
SCAN json_each VIRTUAL TABLE INDEX 1:
CREATE BLOOM FILTER
LIST SUBQUERY 47
SCAN json_each VIRTUAL TABLE INDEX 1:
CREATE BLOOM FILTER
UNION ALL
SEARCH l USING INTEGER PRIMARY KEY (rowid=?)
LIST SUBQUERY 23
SCAN CONSTANT ROW
LIST SUBQUERY 24
SCAN json_each VIRTUAL TABLE INDEX 1:
CREATE BLOOM FILTER
LIST SUBQUERY 47
SCAN json_each VIRTUAL TABLE INDEX 1:
CREATE BLOOM FILTER
UNION ALL
SEARCH l USING INTEGER PRIMARY KEY (rowid=?)
LIST SUBQUERY 26
SCAN account_identities USING COVERING INDEX account_identities_in_address_book
LIST SUBQUERY 27
SCAN json_each VIRTUAL TABLE INDEX 1:
CREATE BLOOM FILTER
LIST SUBQUERY 47
SCAN json_each VIRTUAL TABLE INDEX 1:
CREATE BLOOM FILTER
UNION ALL
SEARCH l USING INTEGER PRIMARY KEY (rowid=?)
LIST SUBQUERY 32
MERGE (UNION)
LEFT
MERGE (UNION)
LEFT
SEARCH aliases USING COVERING INDEX aliases_displayed (aliasable_type=?)
RIGHT
SEARCH notes USING INDEX notes_by_notable_type_notable_id (notable_type=?)
RIGHT
SCAN m USING INDEX sender_bot_moves_by_identity_id
CORRELATED SCALAR SUBQUERY 31
SEARCH sender_bot_moves USING COVERING INDEX sender_bot_moves_by_identity_id (identity_id=?)
LIST SUBQUERY 33
SCAN json_each VIRTUAL TABLE INDEX 1:
CREATE BLOOM FILTER
LIST SUBQUERY 47
SCAN json_each VIRTUAL TABLE INDEX 1:
CREATE BLOOM FILTER
UNION ALL
SEARCH records USING INDEX records_by_entity_type_entity_id (entity_type=? AND entity_id=?)
REUSE LIST SUBQUERY 47
UNION ALL
SEARCH persons USING INTEGER PRIMARY KEY (rowid=?)
REUSE LIST SUBQUERY 47
UNION ALL
SEARCH p USING INTEGER PRIMARY KEY (rowid=?)
REUSE LIST SUBQUERY 47
CORRELATED SCALAR SUBQUERY 37
SEARCH l USING COVERING INDEX identity_links_by_person_id (person_id=?)
CORRELATED SCALAR SUBQUERY 38
SEARCH ml USING COVERING INDEX identity_links_by_person_id (person_id=?)
CORRELATED SCALAR SUBQUERY 43
SEARCH me USING INDEX identity_link_events_by_from_person_id (from_person_id=?)
CORRELATED SCALAR SUBQUERY 42
SEARCH stay USING INDEX identity_link_events_by_to_person_id (to_person_id=? AND rowid<?)
CORRELATED SCALAR SUBQUERY 39
SEARCH s USING COVERING INDEX identity_link_events_by_identity_id (identity_id=? AND rowid<?)
CORRELATED SCALAR SUBQUERY 41
SEARCH went USING INTEGER PRIMARY KEY (rowid=?)
CORRELATED SCALAR SUBQUERY 40
SEARCH w USING COVERING INDEX identity_link_events_by_identity_id (identity_id=? AND rowid>?)
CORRELATED SCALAR SUBQUERY 44
SEARCH mb USING INDEX sender_bot_moves_by_from_person_id (from_person_id=?)
UNION ALL
SEARCH a USING INDEX task_assignments_by_assignee_type_assignee_id (assignee_type=?)
SEARCH t USING INTEGER PRIMARY KEY (rowid=?)
SCAN m VIRTUAL TABLE INDEX 1: LEFT-JOIN
LIST SUBQUERY 47
SCAN json_each VIRTUAL TABLE INDEX 1:
CREATE BLOOM FILTER
SCAN (subquery-46)
REUSE LIST SUBQUERY 47
USE TEMP B-TREE FOR DISTINCT
```

## tags

No statement read 0.2 MB or took 5 ms warm.

## projects

No statement read 0.2 MB or took 5 ms warm.

## organizations

No statement read 0.2 MB or took 5 ms warm.

## memories

No statement read 0.2 MB or took 5 ms warm.

## posts

No statement read 0.2 MB or took 5 ms warm.

