messages ana: 3488 ms cold, 12.0 MB, 82 statement runs
messages mar: 4847 ms cold, 17.7 MB, 82 statement runs
messages val: 4197 ms cold, 17.5 MB, 82 statement runs
mail ana: 6312 ms cold, 24.3 MB, 188 statement runs
mail mar: 7770 ms cold, 34.4 MB, 188 statement runs
mail val: 8234 ms cold, 35.0 MB, 188 statement runs
people ana: 8822 ms cold, 44.8 MB, 85 statement runs
people mar: 4140 ms cold, 44.3 MB, 85 statement runs
people val: 3570 ms cold, 49.3 MB, 85 statement runs

### messages: 58 ms cold

```sql
SELECT term, doc FROM message_words_vocab WHERE col = 'normalized_text' AND term >= ? AND term <= ? LIMIT 1
```

```text
3/0 SCAN message_words_vocab VIRTUAL TABLE INDEX 1543:
```

### messages: 3074, 4419, 3795, 3267, 4077, 4130 ms cold

```sql
WITH d(id) AS MATERIALIZED (SELECT rowid AS id FROM message_words WHERE message_words MATCH ? UNION SELECT rowid FROM message_stems WHERE message_stems MATCH ? UNION SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?) UNION SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') AND (att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?) OR att.id IN (SELECT rowid FROM transcript_stems WHERE transcript_stems MATCH ?)) UNION SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND att.id IN (SELECT rowid FROM attachment_name_words WHERE attachment_name_words MATCH ?)), f(id, rank) AS MATERIALIZED (SELECT rowid, bm25(message_stems, 1.0, 0.0) FROM message_stems WHERE message_stems MATCH ?), s(id, tier) AS MATERIALIZED (SELECT att.attachable_id, min(CASE WHEN (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') THEN 1 ELSE 4 END) FROM attachments att WHERE att.attachable_type='message' AND att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?) GROUP BY att.attachable_id UNION ALL SELECT attachable_id, 3 FROM (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND att.id IN (SELECT rowid FROM attachment_name_words WHERE attachment_name_words MATCH ?)) UNION ALL SELECT attachable_id, 2 FROM (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') AND (att.id IN (SELECT rowid FROM transcript_stems WHERE transcript_stems MATCH ?))) UNION ALL SELECT attachable_id, 5 FROM (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') AND 0)), x(id) AS MATERIALIZED (SELECT rowid FROM message_words WHERE message_words MATCH ?), b(id) AS MATERIALIZED (SELECT rowid FROM message_words WHERE message_words MATCH ?) SELECT m.id AS id, f.rank AS relevance FROM d CROSS JOIN messages m JOIN chats c ON c.id=m.chat_id JOIN accounts ac ON ac.id=m.account_id LEFT JOIN identities i ON i.id=m.sender_identity_id LEFT JOIN f ON f.id=m.id WHERE (m.id=d.id AND (m.deleted_at IS NULL AND ((ac.provider=? AND ac.external_id=?) AND c.searchable=1) AND ((m.id IN (SELECT rowid FROM message_words WHERE message_words MATCH ?) OR m.id IN (SELECT rowid FROM message_stems WHERE message_stems MATCH ?) OR m.id IN (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?)  …
```

```text
3/0 MATERIALIZE d
6/3 MERGE (UNION)
8/6 LEFT
10/8 MERGE (UNION)
12/10 LEFT
15/12 SCAN message_words VIRTUAL TABLE INDEX 64:M2
25/10 RIGHT
28/25 SCAN message_stems VIRTUAL TABLE INDEX 64:M2
71/6 RIGHT
73/71 MERGE (UNION)
75/73 LEFT
77/75 MERGE (UNION)
79/77 LEFT
82/79 SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
89/79 LIST SUBQUERY 3
92/89 SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
101/89 CREATE BLOOM FILTER
114/77 RIGHT
118/114 SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
126/114 LIST SUBQUERY 5
129/126 SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
138/126 CREATE BLOOM FILTER
150/114 LIST SUBQUERY 6
153/150 SCAN transcript_stems VIRTUAL TABLE INDEX 0:M2
162/150 CREATE BLOOM FILTER
221/73 RIGHT
224/221 SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
231/221 LIST SUBQUERY 8
234/231 SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
243/231 CREATE BLOOM FILTER
325/0 MATERIALIZE f
328/325 SCAN message_stems VIRTUAL TABLE INDEX 0:M2
352/0 SCAN d
356/0 SEARCH m USING INTEGER PRIMARY KEY (rowid=?)
364/0 LIST SUBQUERY 23
367/364 SCAN message_words VIRTUAL TABLE INDEX 0:M2
376/364 CREATE BLOOM FILTER
388/0 LIST SUBQUERY 24
391/388 SCAN message_stems VIRTUAL TABLE INDEX 0:M2
400/388 CREATE BLOOM FILTER
412/0 LIST SUBQUERY 31
415/412 MERGE (UNION)
417/415 LEFT
419/417 MERGE (UNION)
421/419 LEFT
424/421 SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
431/421 LIST SUBQUERY 25
434/431 SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
443/431 CREATE BLOOM FILTER
456/419 RIGHT
460/456 SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
468/456 LIST SUBQUERY 27
471/468 SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
480/468 CREATE BLOOM FILTER
492/456 LIST SUBQUERY 28
495/492 SCAN transcript_stems VIRTUAL TABLE INDEX 0:M2
504/492 CREATE BLOOM FILTER
563/415 RIGHT
566/563 SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
573/563 LIST SUBQUERY 30
576/573 SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
585/573 CREATE BLOOM FILTER
605/415 CREATE BLOOM FILTER
615/415 CREATE BLOOM FILTER
642/0 LIST SUBQUERY 32
646/642 MATERIALIZE x
649/646 SCAN message_words VIRTUAL TABLE INDEX 0:M2
662/642 SCAN x
668/642 CREATE BLOOM FILTER
684/0 SEARCH ac USING INTEGER PRIMARY KEY (rowid=?)
691/0 SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
700/0 BLOOM FILTER ON f (id=?)
710/0 SEARCH f USING AUTOMATIC COVERING INDEX (id=?) LEFT-JOIN
721/0 LIST SUBQUERY 33
725/721 MATERIALIZE b
728/725 SCAN message_words VIRTUAL TABLE INDEX 0:M2
741/721 SCAN b
747/721 CREATE BLOOM FILTER
769/0 CORRELATED SCALAR SUBQUERY 34
773/769 MATERIALIZE s
775/773 COMPOUND QUERY
776/775 LEFT-MOST SUBQUERY
783/776 SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
791/776 LIST SUBQUERY 11
794/791 SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
803/791 CREATE BLOOM FILTER
856/775 UNION ALL
858/856 SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
865/856 LIST SUBQUERY 13
868/865 SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
877/865 CREATE BLOOM FILTER
891/775 UNION ALL
894/891 SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
902/891 LIST SUBQUERY 16
905/902 SCAN transcript_stems VIRTUAL TABLE INDEX 0:M2
914/902 CREATE BLOOM FILTER
941/775 UNION ALL
945/941 SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
976/769 BLOOM FILTER ON s (id=?)
986/769 SEARCH s USING AUTOMATIC COVERING INDEX (id=?)
1021/0 USE TEMP B-TREE FOR ORDER BY
```

### messages: 215, 217, 200 ms cold

```sql
SELECT c.external_id AS chat, c.last_message_at AS newest, (SELECT max(m.sent_at) FROM messages m WHERE m.chat_id = c.id AND m.deleted_at IS NULL) AS held, (SELECT count(*) FROM sync_ranges r WHERE r.chat_id = c.id) AS stretches, EXISTS (SELECT 1 FROM sync_cursors s WHERE s.account_id = c.account_id AND s.key = 'history_start:' || c.external_id AND NOT EXISTS (SELECT 1 FROM sync_ranges r WHERE r.chat_id = c.id AND r.from_key < CAST(s.value AS INTEGER))) AS start, (SELECT s.updated_at FROM sync_cursors s WHERE s.account_id = c.account_id AND s.key = 'fetched:' || c.external_id) AS fetched FROM chats c WHERE c.account_id = ? AND c.external_id IN (SELECT value FROM json_each(?))
```

```text
3/0 SEARCH c USING INDEX sqlite_autoindex_chats_1 (account_id=? AND external_id=?)
9/0 LIST SUBQUERY 6
11/9 SCAN json_each VIRTUAL TABLE INDEX 1:
34/0 CORRELATED SCALAR SUBQUERY 1
40/34 SEARCH m USING INDEX messages_by_time (chat_id=?)
58/0 CORRELATED SCALAR SUBQUERY 2
63/58 SEARCH r USING COVERING INDEX sqlite_autoindex_sync_ranges_1 (chat_id=?)
75/0 CORRELATED SCALAR SUBQUERY 4
80/75 SEARCH s USING INDEX sqlite_autoindex_sync_cursors_1 (account_id=? AND key=?)
90/75 CORRELATED SCALAR SUBQUERY 3
94/90 SEARCH r USING COVERING INDEX sqlite_autoindex_sync_ranges_1 (chat_id=? AND from_key<?)
112/0 CORRELATED SCALAR SUBQUERY 5
117/112 SEARCH s USING INDEX sqlite_autoindex_sync_cursors_1 (account_id=? AND key=?)
```

### messages: 86, 67 ms cold

```sql
WITH d(id) AS MATERIALIZED (SELECT rowid AS id FROM message_words WHERE message_words MATCH ? UNION SELECT rowid FROM message_stems WHERE message_stems MATCH ? UNION SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND NOT (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') AND att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?) UNION SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') AND (att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?) OR att.id IN (SELECT rowid FROM transcript_stems WHERE transcript_stems MATCH ?)) UNION SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND att.id IN (SELECT rowid FROM attachment_name_words WHERE attachment_name_words MATCH ?)), f(id, rank) AS MATERIALIZED (SELECT rowid, bm25(message_stems, 1.0, 0.0) FROM message_stems WHERE message_stems MATCH ?), s(id, tier) AS MATERIALIZED (SELECT att.attachable_id, min(CASE WHEN (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') THEN 1 ELSE 4 END) FROM attachments att WHERE att.attachable_type='message' AND att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?) GROUP BY att.attachable_id UNION ALL SELECT attachable_id, 3 FROM (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND att.id IN (SELECT rowid FROM attachment_name_words WHERE attachment_name_words MATCH ?)) UNION ALL SELECT attachable_id, 2 FROM (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') AND (att.id IN (SELECT rowid FROM transcript_stems WHERE transcript_stems MATCH ?))) UNION ALL SELECT attachable_id, 5 FROM (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='message' AND (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') AND 0)), x(id) AS MATERIALIZED (SELECT rowid FROM message_words WHERE message_words MATCH ?) SELECT ac.provider AS provider, ac.external_id AS account, c.external_id AS id, c.title AS name, count(*) AS count FROM d CROSS JOIN messages m JOIN chats c ON c.id=m.chat_id JOIN accounts ac ON ac.id=m.account_id LEFT JOIN identities i ON i.id=m.sender_identity_id WHERE (m.id=d.id AND (m.deleted_at IS NULL AND ((ac.provider=? AND ac.external_id=?) AND c.searchable=1) AND ((m.id IN (SELECT rowid FROM message_words WHERE message_words MATCH ?) OR m.id IN (SELECT rowid FROM message_stems WHERE message_stems MATCH ?) OR m.id IN (SELECT att.attachable_id FROM attachments att WHERE att.attachable_typ …
```

```text
3/0 MATERIALIZE d
6/3 MERGE (UNION)
8/6 LEFT
10/8 MERGE (UNION)
12/10 LEFT
15/12 SCAN message_words VIRTUAL TABLE INDEX 64:M2
25/10 RIGHT
28/25 SCAN message_stems VIRTUAL TABLE INDEX 64:M2
71/6 RIGHT
73/71 MERGE (UNION)
75/73 LEFT
77/75 MERGE (UNION)
79/77 LEFT
83/79 SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
91/79 LIST SUBQUERY 3
94/91 SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
103/91 CREATE BLOOM FILTER
132/77 RIGHT
136/132 SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
144/132 LIST SUBQUERY 5
147/144 SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
156/144 CREATE BLOOM FILTER
168/132 LIST SUBQUERY 6
171/168 SCAN transcript_stems VIRTUAL TABLE INDEX 0:M2
180/168 CREATE BLOOM FILTER
239/73 RIGHT
242/239 SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
249/239 LIST SUBQUERY 8
252/249 SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
261/249 CREATE BLOOM FILTER
353/0 SCAN d
357/0 SEARCH m USING INTEGER PRIMARY KEY (rowid=?)
365/0 LIST SUBQUERY 22
368/365 SCAN message_words VIRTUAL TABLE INDEX 0:M2
377/365 CREATE BLOOM FILTER
389/0 LIST SUBQUERY 23
392/389 SCAN message_stems VIRTUAL TABLE INDEX 0:M2
401/389 CREATE BLOOM FILTER
413/0 LIST SUBQUERY 30
416/413 MERGE (UNION)
418/416 LEFT
420/418 MERGE (UNION)
422/420 LEFT
426/422 SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
434/422 LIST SUBQUERY 24
437/434 SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
446/434 CREATE BLOOM FILTER
475/420 RIGHT
479/475 SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
487/475 LIST SUBQUERY 26
490/487 SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
499/487 CREATE BLOOM FILTER
511/475 LIST SUBQUERY 27
514/511 SCAN transcript_stems VIRTUAL TABLE INDEX 0:M2
523/511 CREATE BLOOM FILTER
582/416 RIGHT
585/582 SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
592/582 LIST SUBQUERY 29
595/592 SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
604/592 CREATE BLOOM FILTER
624/416 CREATE BLOOM FILTER
634/416 CREATE BLOOM FILTER
658/0 SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
663/0 SEARCH ac USING INTEGER PRIMARY KEY (rowid=?)
670/0 SEARCH i USING INTEGER PRIMARY KEY (rowid=?) LEFT-JOIN
675/0 USE TEMP B-TREE FOR GROUP BY
```

### mail: 2627, 3207, 3653 ms cold

```sql
WITH d(id) AS MATERIALIZED (SELECT rowid AS id FROM email_words WHERE email_words MATCH ? UNION SELECT rowid FROM email_stems WHERE email_stems MATCH ? UNION SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='email' AND att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?) UNION SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='email' AND (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') AND (att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?)) UNION SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='email' AND att.id IN (SELECT rowid FROM attachment_name_words WHERE attachment_name_words MATCH ?)), f(id, rank) AS MATERIALIZED (SELECT rowid, bm25(email_stems, 1.0, 0.0) FROM email_stems WHERE email_stems MATCH ?), s(id, tier) AS MATERIALIZED (SELECT att.attachable_id, min(CASE WHEN (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') THEN 1 ELSE 4 END) FROM attachments att WHERE att.attachable_type='email' AND att.id IN (SELECT rowid FROM attachment_words WHERE attachment_words MATCH ?) GROUP BY att.attachable_id UNION ALL SELECT attachable_id, 3 FROM (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='email' AND att.id IN (SELECT rowid FROM attachment_name_words WHERE attachment_name_words MATCH ?)) UNION ALL SELECT attachable_id, 2 FROM (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='email' AND (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') AND 0) UNION ALL SELECT attachable_id, 5 FROM (SELECT att.attachable_id FROM attachments att WHERE att.attachable_type='email' AND (coalesce(att.extractor,'') LIKE 'speech:%' OR att.kind IN ('voice','video_note') OR coalesce(att.mime,'')='audio/ogg') AND 0)), x(id) AS MATERIALIZED (SELECT rowid FROM email_words WHERE email_words MATCH ?), b(id) AS MATERIALIZED (SELECT rowid FROM email_words WHERE email_words MATCH ?) SELECT m.id AS id, f.rank AS relevance FROM d CROSS JOIN (SELECT id, account_id, email_thread_id AS chat_id, external_id, deleted_at, from_identity_id AS sender_identity_id, outgoing, read, flagged, coalesce(sent_at, received_at) AS sent_at, coalesce(subject, '') || char(10, 10) || coalesce(body_text, '') AS text FROM emails) m JOIN (SELECT id, account_id, external_id, subject AS title, 1 AS searchable FROM email_threads) c ON c.id=m.chat_id JOIN accounts ac ON ac.id=m.account_id LEFT JOIN identities i ON i.id=m.sender_identity_id LEFT JOIN f ON f.id=m.id WHERE (m.id=d.id AND (m.deleted_at IS NULL AND ((ac.provider=? AND ac.external_id=?) AND c.searchable=1) AND ((m.id IN (SELECT rowid FROM email_words WHERE email_words MATCH ?) OR m.id IN (SELECT rowid FROM email_stems WHERE email_stems MATCH ?) OR m.id IN (SELECT att.attachabl …
```

```text
3/0 MATERIALIZE d
6/3 MERGE (UNION)
8/6 LEFT
10/8 MERGE (UNION)
12/10 LEFT
15/12 SCAN email_words VIRTUAL TABLE INDEX 64:M2
25/10 RIGHT
28/25 SCAN email_stems VIRTUAL TABLE INDEX 64:M2
71/6 RIGHT
73/71 MERGE (UNION)
75/73 LEFT
77/75 MERGE (UNION)
79/77 LEFT
82/79 SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
89/79 LIST SUBQUERY 3
92/89 SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
101/89 CREATE BLOOM FILTER
114/77 RIGHT
118/114 SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
126/114 LIST SUBQUERY 5
129/126 SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
138/126 CREATE BLOOM FILTER
197/73 RIGHT
200/197 SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
207/197 LIST SUBQUERY 7
210/207 SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
219/207 CREATE BLOOM FILTER
301/0 MATERIALIZE f
304/301 SCAN email_stems VIRTUAL TABLE INDEX 0:M2
329/0 SCAN d
333/0 SEARCH emails USING INTEGER PRIMARY KEY (rowid=?)
341/0 LIST SUBQUERY 23
344/341 SCAN email_words VIRTUAL TABLE INDEX 0:M2
353/341 CREATE BLOOM FILTER
365/0 LIST SUBQUERY 24
368/365 SCAN email_stems VIRTUAL TABLE INDEX 0:M2
377/365 CREATE BLOOM FILTER
389/0 LIST SUBQUERY 30
392/389 MERGE (UNION)
394/392 LEFT
396/394 MERGE (UNION)
398/396 LEFT
401/398 SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
408/398 LIST SUBQUERY 25
411/408 SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
420/408 CREATE BLOOM FILTER
433/396 RIGHT
437/433 SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
445/433 LIST SUBQUERY 27
448/445 SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
457/445 CREATE BLOOM FILTER
516/392 RIGHT
519/516 SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
526/516 LIST SUBQUERY 29
529/526 SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
538/526 CREATE BLOOM FILTER
558/392 CREATE BLOOM FILTER
568/392 CREATE BLOOM FILTER
595/0 LIST SUBQUERY 31
599/595 MATERIALIZE x
602/599 SCAN email_words VIRTUAL TABLE INDEX 0:M2
615/595 SCAN x
621/595 CREATE BLOOM FILTER
637/0 SEARCH ac USING INTEGER PRIMARY KEY (rowid=?)
644/0 SEARCH email_threads USING INTEGER PRIMARY KEY (rowid=?)
651/0 BLOOM FILTER ON f (id=?)
661/0 SEARCH f USING AUTOMATIC COVERING INDEX (id=?) LEFT-JOIN
672/0 LIST SUBQUERY 32
676/672 MATERIALIZE b
679/676 SCAN email_words VIRTUAL TABLE INDEX 0:M2
692/672 SCAN b
698/672 CREATE BLOOM FILTER
720/0 CORRELATED SCALAR SUBQUERY 33
724/720 MATERIALIZE s
726/724 COMPOUND QUERY
727/726 LEFT-MOST SUBQUERY
734/727 SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
742/727 LIST SUBQUERY 10
745/742 SCAN attachment_words VIRTUAL TABLE INDEX 0:M1
754/742 CREATE BLOOM FILTER
807/726 UNION ALL
809/807 SEARCH att USING COVERING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
816/807 LIST SUBQUERY 12
819/816 SCAN attachment_name_words VIRTUAL TABLE INDEX 0:M1
828/816 CREATE BLOOM FILTER
842/726 UNION ALL
846/842 SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
870/726 UNION ALL
874/870 SEARCH att USING INDEX sqlite_autoindex_attachments_1 (attachable_type=?)
905/720 BLOOM FILTER ON s (id=?)
915/720 SEARCH s USING AUTOMATIC COVERING INDEX (id=?)
953/0 USE TEMP B-TREE FOR ORDER BY
```

### mail: 54, 129, 119 ms cold

```sql
SELECT b.id, b.subject, coalesce(b.sent_at, b.received_at, b.created_at) AS at FROM email_subjects_fts f JOIN emails b ON b.id = f.rowid WHERE email_subjects_fts MATCH ? AND b.deleted_at IS NULL ORDER BY at DESC, id DESC LIMIT 1000
```

```text
5/0 SCAN f VIRTUAL TABLE INDEX 0:M1
10/0 SEARCH b USING INTEGER PRIMARY KEY (rowid=?)
30/0 USE TEMP B-TREE FOR ORDER BY
```

### mail: 183, 179, 181 ms cold

```sql
SELECT e.id FROM emails e JOIN accounts a ON a.id = e.account_id WHERE e.id IN (SELECT value FROM json_each(?)) AND e.deleted_at IS NULL AND ((a.provider = ? AND a.external_id = ?))
```

```text
4/0 SEARCH a USING COVERING INDEX sqlite_autoindex_accounts_1 (provider=? AND external_id=?)
12/0 SEARCH e USING INDEX emails_by_time (account_id=?)
20/0 LIST SUBQUERY 1
23/20 SCAN json_each VIRTUAL TABLE INDEX 1:
32/20 CREATE BLOOM FILTER
```

### people: 2028, 2136, 375 ms cold

```sql
SELECT person, count(*) AS n, sum(bulk) AS bulk, sum(auto) AS auto, sum(null_return) AS null_return, sum(bulk OR listed) AS listed FROM (SELECT l.person_id AS person, EXISTS (SELECT 1 FROM email_mailboxes m JOIN mailboxes b ON b.id = m.mailbox_id WHERE m.email_id = e.id AND b.kind = 'bulk') AS bulk, json_extract(e.headers, '$."auto-submitted"') IS NOT NULL AS auto, json_extract(e.headers, '$."null-return-path"') IS 1 AS null_return, coalesce(json_extract(e.headers, '$."list-id"'), json_extract(e.metadata, '$.listId')) IS NOT NULL OR json_extract(e.headers, '$."list-unsubscribe"') IS 1 OR json_extract(e.headers, '$."list-unsubscribe-post"') IS 1 OR json_extract(e.headers, '$."feedback-id"') IS 1 OR json_extract(e.headers, '$.precedence') IN ('bulk', 'junk') AS listed FROM emails e JOIN identity_links l ON l.identity_id = e.from_identity_id WHERE e.outgoing IS NOT 1 AND e.deleted_at IS NULL AND l.person_id IN (SELECT value FROM json_each(?))) GROUP BY 1
```

```text
8/0 SEARCH l USING COVERING INDEX identity_links_by_person_id (person_id=?)
12/0 LIST SUBQUERY 2
14/12 SCAN json_each VIRTUAL TABLE INDEX 1:
30/0 SEARCH e USING INDEX emails_by_from_identity_id (from_identity_id=?)
48/0 CORRELATED SCALAR SUBQUERY 1
53/48 SEARCH m USING COVERING INDEX sqlite_autoindex_email_mailboxes_1 (email_id=?)
59/48 SEARCH b USING INTEGER PRIMARY KEY (rowid=?)
86/0 CORRELATED SCALAR SUBQUERY 1
91/86 SEARCH m USING COVERING INDEX sqlite_autoindex_email_mailboxes_1 (email_id=?)
97/86 SEARCH b USING INTEGER PRIMARY KEY (rowid=?)
```

### people: 6648, 1846, 3157 ms cold

```sql
SELECT l.person_id AS person, max(t) AS at FROM (SELECT sender_identity_id AS identity, max(sent_at) AS t FROM messages WHERE sender_identity_id IN (SELECT identity_id FROM identity_links WHERE person_id IN (SELECT value FROM json_each(?))) AND deleted_at IS NULL GROUP BY 1 UNION ALL SELECT from_identity_id, max(coalesce(sent_at, received_at)) FROM emails WHERE from_identity_id IN (SELECT identity_id FROM identity_links WHERE person_id IN (SELECT value FROM json_each(?))) AND deleted_at IS NULL GROUP BY 1 UNION ALL SELECT identity_id, max(last_messaged_at) FROM account_identities WHERE identity_id IN (SELECT identity_id FROM identity_links WHERE person_id IN (SELECT value FROM json_each(?))) GROUP BY 1) x JOIN identity_links l ON l.identity_id = x.identity GROUP BY 1
```

```text
2/0 CO-ROUTINE x
3/2 COMPOUND QUERY
4/3 LEFT-MOST SUBQUERY
11/4 SEARCH messages USING INDEX messages_by_sender_identity_id (sender_identity_id=?)
15/4 LIST SUBQUERY 2
17/15 SEARCH identity_links USING COVERING INDEX identity_links_by_person_id (person_id=?)
21/15 LIST SUBQUERY 1
23/21 SCAN json_each VIRTUAL TABLE INDEX 1:
83/3 UNION ALL
90/83 SEARCH emails USING INDEX emails_by_from_identity_id (from_identity_id=?)
94/83 LIST SUBQUERY 5
96/94 SEARCH identity_links USING COVERING INDEX identity_links_by_person_id (person_id=?)
100/94 LIST SUBQUERY 4
102/100 SCAN json_each VIRTUAL TABLE INDEX 1:
164/3 UNION ALL
171/164 SEARCH account_identities USING INDEX account_identities_by_identity_id (identity_id=?)
175/164 LIST SUBQUERY 8
177/175 SEARCH identity_links USING COVERING INDEX identity_links_by_person_id (person_id=?)
181/175 LIST SUBQUERY 7
183/181 SCAN json_each VIRTUAL TABLE INDEX 1:
247/0 SCAN x
250/0 SEARCH l USING INTEGER PRIMARY KEY (rowid=?)
253/0 USE TEMP B-TREE FOR GROUP BY
```

### people: 58 ms cold

```sql
SELECT sender_identity_id AS identity, count(*) AS n FROM messages WHERE sender_identity_id IN (SELECT identity_id FROM identity_links WHERE person_id IN (SELECT value FROM json_each(?))) GROUP BY 1
```

```text
6/0 SEARCH messages USING COVERING INDEX messages_by_sender_identity_id (sender_identity_id=?)
10/0 LIST SUBQUERY 2
12/10 SEARCH identity_links USING COVERING INDEX identity_links_by_person_id (person_id=?)
16/10 LIST SUBQUERY 1
18/16 SCAN json_each VIRTUAL TABLE INDEX 1:
```

chat tie, every person, as shipped: 43 ms cold, 2.1 MB read, 0 rows
```text
SEARCH l USING COVERING INDEX identity_links_by_person_id (person_id=?)
LIST SUBQUERY 7
SCAN json_each VIRTUAL TABLE INDEX 1:
LIST SUBQUERY 3
SCAN c
CORRELATED SCALAR SUBQUERY 1
SEARCH o USING INDEX messages_by_time (chat_id=?)
CORRELATED SCALAR SUBQUERY 2
SEARCH i USING INDEX messages_by_time (chat_id=?)
SEARCH m USING COVERING INDEX sqlite_autoindex_chat_members_1 (chat_id=?)
CREATE BLOOM FILTER
CORRELATED SCALAR SUBQUERY 6
SEARCH s USING COVERING INDEX messages_by_sender_chat (sender_identity_id=?)
SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
CORRELATED SCALAR SUBQUERY 4
SEARCH o USING INDEX messages_by_time (chat_id=?)
CORRELATED SCALAR SUBQUERY 5
SEARCH i USING INDEX messages_by_time (chat_id=?)
```

The store already holds `messages_by_sender_chat`, so the run stopped at the step that adds it to a copy.
