messages ana: 2136 ms cold, 8.1 MB, 38 statement runs, failed: search stopped at its time limit of 2s — the query is valid;
messages mar: 2173 ms cold, 8.9 MB, 38 statement runs, failed: search stopped at its time limit of 2s — the query is valid;
messages val: 2095 ms cold, 8.1 MB, 38 statement runs, failed: search stopped at its time limit of 2s — the query is valid;
mail ana: 2053 ms cold, 7.4 MB, 21 statement runs, failed: search stopped at its time limit of 2s — the query is valid;
mail mar: 2067 ms cold, 8.9 MB, 21 statement runs, failed: search stopped at its time limit of 2s — the query is valid;
mail val: 2056 ms cold, 8.5 MB, 21 statement runs, failed: search stopped at its time limit of 2s — the query is valid;
people ana: 7213 ms cold, 36.7 MB, 86 statement runs
people mar: 6946 ms cold, 36.7 MB, 86 statement runs
people val: 1162 ms cold, 36.8 MB, 86 statement runs

### messages: 95 ms cold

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

### people: 7166, 6898, 1147 ms cold

```sql
WITH only(id) AS (SELECT value FROM json_each(?)) SELECT DISTINCT person, tie FROM (SELECT l.person_id AS person, 'chat' AS tie FROM identity_links l WHERE (l.identity_id IN (SELECT m.identity_id FROM chats c JOIN chat_members m ON m.chat_id = c.id WHERE c.kind = 'dialog' AND (EXISTS (SELECT 1 FROM messages o WHERE o.chat_id = c.id AND o.outgoing = 1) OR NOT EXISTS (SELECT 1 FROM messages i WHERE i.chat_id = c.id AND i.outgoing IS NOT 1))) OR EXISTS (SELECT 1 FROM messages s JOIN chats c ON c.id = s.chat_id WHERE s.sender_identity_id = l.identity_id AND s.outgoing IS NOT 1 AND c.kind = 'dialog' AND (EXISTS (SELECT 1 FROM messages o WHERE o.chat_id = c.id AND o.outgoing = 1) OR NOT EXISTS (SELECT 1 FROM messages i WHERE i.chat_id = c.id AND i.outgoing IS NOT 1)))) AND l.person_id IN (SELECT id FROM only) UNION ALL SELECT l.person_id AS person, 'small-group' AS tie FROM identity_links l WHERE (l.identity_id IN (SELECT m.identity_id FROM chats c JOIN chat_members m ON m.chat_id = c.id WHERE c.kind = 'group' AND coalesce(c.participants_count, (SELECT mc.listed_count FROM member_counts mc WHERE mc.chat_id = c.id ORDER BY mc.date DESC LIMIT 1)) <= 10) OR EXISTS (SELECT 1 FROM messages s JOIN chats c ON c.id = s.chat_id WHERE s.sender_identity_id = l.identity_id AND s.outgoing IS NOT 1 AND c.kind = 'group' AND coalesce(c.participants_count, (SELECT mc.listed_count FROM member_counts mc WHERE mc.chat_id = c.id ORDER BY mc.date DESC LIMIT 1)) <= 10)) AND l.person_id IN (SELECT id FROM only) UNION ALL SELECT l.person_id AS person, 'mail' AS tie FROM identity_links l WHERE l.identity_id IN (SELECT r.identity_id FROM emails e JOIN email_recipients r ON r.email_id = e.id WHERE e.outgoing = 1 AND e.deleted_at IS NULL AND e.draft IS NOT 1 AND r.identity_id IS NOT NULL) AND l.person_id IN (SELECT id FROM only) UNION ALL SELECT l.person_id AS person, 'meeting' AS tie FROM identity_links l WHERE l.identity_id IN (SELECT identity_id FROM meeting_participants UNION ALL SELECT identity_id FROM calendar_entry_participants WHERE resource = 0 AND identity_id IS NOT NULL) AND l.person_id IN (SELECT id FROM only) UNION ALL SELECT l.person_id AS person, 'crm' AS tie FROM identity_links l WHERE l.identity_id IN (SELECT NULL WHERE 0) AND l.person_id IN (SELECT id FROM only) UNION ALL SELECT l.person_id AS person, 'phone-book' AS tie FROM identity_links l WHERE l.identity_id IN (SELECT identity_id FROM account_identities WHERE address_book = 1) AND l.person_id IN (SELECT id FROM only) UNION ALL SELECT l.person_id AS person, 'marked' AS tie FROM identity_links l WHERE l.identity_id IN (SELECT aliasable_id FROM aliases WHERE aliasable_type = 'identity' AND display = 1 UNION SELECT notable_id FROM notes WHERE notable_type = 'identity' AND deleted_at IS NULL UNION SELECT m.identity_id FROM sender_bot_moves m WHERE m.author = 'owner' AND m.to_bot_id IS NULL AND m.id = (SELECT max(id) FROM sender_bot_moves WHERE identity_id = m.identity_id)) AND l.person_id IN (SELECT id FROM only) …
```

```text
2/0 CO-ROUTINE (subquery-46)
3/2 COMPOUND QUERY
4/3 LEFT-MOST SUBQUERY
6/4 SEARCH l USING COVERING INDEX identity_links_by_person_id (person_id=?)
10/4 LIST SUBQUERY 8
12/10 SCAN json_each VIRTUAL TABLE INDEX 1:
31/4 LIST SUBQUERY 47
34/31 SCAN json_each VIRTUAL TABLE INDEX 1:
43/31 CREATE BLOOM FILTER
54/4 LIST SUBQUERY 4
58/54 SCAN c
63/54 CORRELATED SCALAR SUBQUERY 2
68/63 SEARCH o USING INDEX messages_by_time (chat_id=?)
81/54 CORRELATED SCALAR SUBQUERY 3
86/81 SEARCH i USING INDEX messages_by_time (chat_id=?)
98/54 SEARCH m USING COVERING INDEX sqlite_autoindex_chat_members_1 (chat_id=?)
106/54 CREATE BLOOM FILTER
117/4 CORRELATED SCALAR SUBQUERY 7
123/117 SEARCH s USING INDEX messages_by_sender_identity_id (sender_identity_id=?)
130/117 SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
136/117 CORRELATED SCALAR SUBQUERY 5
141/136 SEARCH o USING INDEX messages_by_time (chat_id=?)
154/117 CORRELATED SCALAR SUBQUERY 6
159/154 SEARCH i USING INDEX messages_by_time (chat_id=?)
181/3 UNION ALL
183/181 SEARCH l USING COVERING INDEX identity_links_by_person_id (person_id=?)
187/181 LIST SUBQUERY 14
189/187 SCAN json_each VIRTUAL TABLE INDEX 1:
208/181 LIST SUBQUERY 47
211/208 SCAN json_each VIRTUAL TABLE INDEX 1:
220/208 CREATE BLOOM FILTER
231/181 LIST SUBQUERY 11
235/231 SCAN c
242/231 CORRELATED SCALAR SUBQUERY 10
248/242 SEARCH mc USING INDEX sqlite_autoindex_member_counts_1 (chat_id=?)
259/231 SEARCH m USING COVERING INDEX sqlite_autoindex_chat_members_1 (chat_id=?)
267/231 CREATE BLOOM FILTER
278/181 CORRELATED SCALAR SUBQUERY 13
284/278 SEARCH s USING INDEX messages_by_sender_identity_id (sender_identity_id=?)
291/278 SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
299/278 CORRELATED SCALAR SUBQUERY 12
305/299 SEARCH mc USING INDEX sqlite_autoindex_member_counts_1 (chat_id=?)
326/3 UNION ALL
328/326 SEARCH l USING INTEGER PRIMARY KEY (rowid=?)
332/326 LIST SUBQUERY 16
335/332 SCAN r
339/332 SEARCH e USING INTEGER PRIMARY KEY (rowid=?)
361/326 LIST SUBQUERY 17
364/361 SCAN json_each VIRTUAL TABLE INDEX 1:
373/361 CREATE BLOOM FILTER
384/326 LIST SUBQUERY 47
387/384 SCAN json_each VIRTUAL TABLE INDEX 1:
396/384 CREATE BLOOM FILTER
408/3 UNION ALL
410/408 SEARCH l USING INTEGER PRIMARY KEY (rowid=?)
414/408 LIST SUBQUERY 20
415/414 COMPOUND QUERY
416/415 LEFT-MOST SUBQUERY
418/416 SCAN meeting_participants USING COVERING INDEX meeting_participants_by_identity_id
424/415 UNION ALL
426/424 SCAN calendar_entry_participants
445/408 LIST SUBQUERY 21
448/445 SCAN json_each VIRTUAL TABLE INDEX 1:
457/445 CREATE BLOOM FILTER
468/408 LIST SUBQUERY 47
471/468 SCAN json_each VIRTUAL TABLE INDEX 1:
480/468 CREATE BLOOM FILTER
492/3 UNION ALL
494/492 SEARCH l USING INTEGER PRIMARY KEY (rowid=?)
498/492 LIST SUBQUERY 23
499/498 SCAN CONSTANT ROW
513/492 LIST SUBQUERY 24
516/513 SCAN json_each VIRTUAL TABLE INDEX 1:
525/513 CREATE BLOOM FILTER
536/492 LIST SUBQUERY 47
539/536 SCAN json_each VIRTUAL TABLE INDEX 1:
548/536 CREATE BLOOM FILTER
560/3 UNION ALL
562/560 SEARCH l USING INTEGER PRIMARY KEY (rowid=?)
566/560 LIST SUBQUERY 26
568/566 SCAN account_identities USING COVERING INDEX account_identities_in_address_book
583/560 LIST SUBQUERY 27
586/583 SCAN json_each VIRTUAL TABLE INDEX 1:
595/583 CREATE BLOOM FILTER
606/560 LIST SUBQUERY 47
609/606 SCAN json_each VIRTUAL TABLE INDEX 1:
618/606 CREATE BLOOM FILTER
630/3 UNION ALL
632/630 SEARCH l USING INTEGER PRIMARY KEY (rowid=?)
636/630 LIST SUBQUERY 32
638/636 MERGE (UNION)
640/638 LEFT
642/640 MERGE (UNION)
644/642 LEFT
647/644 SEARCH aliases USING COVERING INDEX aliases_displayed (aliasable_type=?)
656/642 RIGHT
660/656 SEARCH notes USING INDEX notes_by_notable_type_notable_id (notable_type=?)
705/638 RIGHT
709/705 SCAN m USING INDEX sender_bot_moves_by_identity_id
718/705 CORRELATED SCALAR SUBQUERY 31
723/718 SEARCH sender_bot_moves USING COVERING INDEX sender_bot_moves_by_identity_id (identity_id=?)
783/630 LIST SUBQUERY 33
786/783 SCAN json_each VIRTUAL TABLE INDEX 1:
795/783 CREATE BLOOM FILTER
806/630 LIST SUBQUERY 47
809/806 SCAN json_each VIRTUAL TABLE INDEX 1:
818/806 CREATE BLOOM FILTER
830/3 UNION ALL
833/830 SEARCH records USING INDEX records_by_entity_type_entity_id (entity_type=? AND entity_id=?)
836/830 REUSE LIST SUBQUERY 47
857/3 UNION ALL
859/857 SEARCH persons USING INTEGER PRIMARY KEY (rowid=?)
861/857 REUSE LIST SUBQUERY 47
874/3 UNION ALL
876/874 SEARCH p USING INTEGER PRIMARY KEY (rowid=?)
878/874 REUSE LIST SUBQUERY 47
886/874 CORRELATED SCALAR SUBQUERY 37
890/886 SEARCH l USING COVERING INDEX identity_links_by_person_id (person_id=?)
902/874 CORRELATED SCALAR SUBQUERY 38
906/902 SEARCH ml USING COVERING INDEX identity_links_by_person_id (person_id=?)
916/874 CORRELATED SCALAR SUBQUERY 43
921/916 SEARCH me USING INDEX identity_link_events_by_from_person_id (from_person_id=?)
958/916 CORRELATED SCALAR SUBQUERY 42
963/958 SEARCH stay USING INDEX identity_link_events_by_to_person_id (to_person_id=? AND rowid<?)
976/958 CORRELATED SCALAR SUBQUERY 39
981/976 SEARCH s USING COVERING INDEX identity_link_events_by_identity_id (identity_id=? AND rowid<?)
998/958 CORRELATED SCALAR SUBQUERY 41
1002/998 SEARCH went USING INTEGER PRIMARY KEY (rowid=?)
1004/998 CORRELATED SCALAR SUBQUERY 40
1009/1004 SEARCH w USING COVERING INDEX identity_link_events_by_identity_id (identity_id=? AND rowid>?)
1049/874 CORRELATED SCALAR SUBQUERY 44
1054/1049 SEARCH mb USING INDEX sender_bot_moves_by_from_person_id (from_person_id=?)
1070/3 UNION ALL
1075/1070 SEARCH a USING INDEX task_assignments_by_assignee_type_assignee_id (assignee_type=?)
1080/1070 SEARCH t USING INTEGER PRIMARY KEY (rowid=?)
1085/1070 SCAN m VIRTUAL TABLE INDEX 1: LEFT-JOIN
1100/1070 LIST SUBQUERY 47
1103/1100 SCAN json_each VIRTUAL TABLE INDEX 1:
1112/1100 CREATE BLOOM FILTER
1138/0 SCAN (subquery-46)
1142/0 REUSE LIST SUBQUERY 47
1157/0 USE TEMP B-TREE FOR DISTINCT
```

chat tie, every person, as shipped: 966 ms cold, 38.4 MB read, 0 rows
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
SEARCH s USING INDEX messages_by_sender_identity_id (sender_identity_id=?)
SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
CORRELATED SCALAR SUBQUERY 4
SEARCH o USING INDEX messages_by_time (chat_id=?)
CORRELATED SCALAR SUBQUERY 5
SEARCH i USING INDEX messages_by_time (chat_id=?)
```

chat tie, every person, with messages(sender_identity_id, outgoing, chat_id): 11 ms cold, 1.8 MB read, 0 rows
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

chat tie, every person, one-to-one chats as dialog, no new index: 3008 ms cold, 38.8 MB read, 0 rows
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
SEARCH s USING INDEX messages_by_sender_identity_id (sender_identity_id=?)
SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
CORRELATED SCALAR SUBQUERY 4
SEARCH o USING INDEX messages_by_time (chat_id=?)
CORRELATED SCALAR SUBQUERY 5
SEARCH i USING INDEX messages_by_time (chat_id=?)
```
