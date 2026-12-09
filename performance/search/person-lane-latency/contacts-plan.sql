-- The contacts query `search all` runs for each name-like word, before and after cli-core #3905, for the word
-- "маша". Account 1 is the Telegram account in both stores this ran on (SELECT id FROM accounts WHERE
-- provider = 'telegram'); '100' stands for the owner's own id, which only leaves one row out.
--   sqlite3 -readonly 'file:<store>?mode=ro' < contacts-plan.sql
.timer on
EXPLAIN QUERY PLAN
SELECT i.id FROM account_identities ai
INNER JOIN identities i ON i.id = ai.identity_id
LEFT JOIN aliases a ON a.aliasable_id = i.id AND a.aliasable_type = 'identity' AND a.display = 1 AND a.account_id = 1
WHERE ai.account_id = 1 AND i.external_id <> '100'
  AND EXISTS (SELECT 1 FROM chat_members JOIN chats ON chats.id = chat_members.chat_id
              WHERE chat_members.identity_id = i.id AND chats.account_id = ai.account_id AND chats.kind = 'dialog')
  AND (i.id IN (SELECT rowid FROM identities_fts WHERE identities_fts MATCH '"маша"')
       OR EXISTS (SELECT 1 FROM aliases ca WHERE ca.aliasable_type='identity' AND ca.display=1 AND ca.account_id=1
                  AND ca.aliasable_id=i.id AND instr(ca.name_folded, 'маша') > 0))
ORDER BY ai.last_messaged_at DESC NULLS LAST LIMIT 11;
SELECT 'old', count(*) FROM (
SELECT i.id FROM account_identities ai
INNER JOIN identities i ON i.id = ai.identity_id
LEFT JOIN aliases a ON a.aliasable_id = i.id AND a.aliasable_type = 'identity' AND a.display = 1 AND a.account_id = 1
WHERE ai.account_id = 1 AND i.external_id <> '100'
  AND EXISTS (SELECT 1 FROM chat_members JOIN chats ON chats.id = chat_members.chat_id
              WHERE chat_members.identity_id = i.id AND chats.account_id = ai.account_id AND chats.kind = 'dialog')
  AND (i.id IN (SELECT rowid FROM identities_fts WHERE identities_fts MATCH '"маша"')
       OR EXISTS (SELECT 1 FROM aliases ca WHERE ca.aliasable_type='identity' AND ca.display=1 AND ca.account_id=1
                  AND ca.aliasable_id=i.id AND instr(ca.name_folded, 'маша') > 0))
ORDER BY ai.last_messaged_at DESC NULLS LAST LIMIT 11);
EXPLAIN QUERY PLAN
SELECT i.id FROM account_identities ai
INNER JOIN identities i ON i.id = ai.identity_id
LEFT JOIN aliases a ON a.aliasable_id = i.id AND a.aliasable_type = 'identity' AND a.display = 1 AND +a.account_id = 1
WHERE ai.account_id = 1 AND i.external_id <> '100'
  AND (EXISTS (SELECT 1 FROM chat_members CROSS JOIN chats ON chats.id = chat_members.chat_id
              WHERE chat_members.identity_id = i.id AND chats.account_id = ai.account_id AND chats.kind = 'dialog')
       OR EXISTS (SELECT 1 FROM chats d WHERE d.account_id = ai.account_id AND d.external_id = i.external_id
                  AND d.kind = 'dialog' AND NOT EXISTS (SELECT 1 FROM chat_members dm WHERE dm.chat_id = d.id)))
  AND (i.id IN (SELECT rowid FROM identities_fts WHERE identities_fts MATCH '"маша"')
       OR EXISTS (SELECT 1 FROM aliases ca WHERE ca.aliasable_type='identity' AND ca.display=1 AND +ca.account_id=1
                  AND ca.aliasable_id=i.id AND instr(ca.name_folded, 'маша') > 0))
ORDER BY ai.last_messaged_at DESC NULLS LAST LIMIT 11;
SELECT 'new', count(*) FROM (
SELECT i.id FROM account_identities ai
INNER JOIN identities i ON i.id = ai.identity_id
LEFT JOIN aliases a ON a.aliasable_id = i.id AND a.aliasable_type = 'identity' AND a.display = 1 AND +a.account_id = 1
WHERE ai.account_id = 1 AND i.external_id <> '100'
  AND (EXISTS (SELECT 1 FROM chat_members CROSS JOIN chats ON chats.id = chat_members.chat_id
              WHERE chat_members.identity_id = i.id AND chats.account_id = ai.account_id AND chats.kind = 'dialog')
       OR EXISTS (SELECT 1 FROM chats d WHERE d.account_id = ai.account_id AND d.external_id = i.external_id
                  AND d.kind = 'dialog' AND NOT EXISTS (SELECT 1 FROM chat_members dm WHERE dm.chat_id = d.id)))
  AND (i.id IN (SELECT rowid FROM identities_fts WHERE identities_fts MATCH '"маша"')
       OR EXISTS (SELECT 1 FROM aliases ca WHERE ca.aliasable_type='identity' AND ca.display=1 AND +ca.account_id=1
                  AND ca.aliasable_id=i.id AND instr(ca.name_folded, 'маша') > 0))
ORDER BY ai.last_messaged_at DESC NULLS LAST LIMIT 11);
