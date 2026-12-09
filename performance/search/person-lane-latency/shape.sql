-- Shapes a copy of the synthetic LifeBench 1x store like a Telegram archive: each private chat named by its partner's
-- user id (as Telegram Desktop exports and a sync save it), no members recorded, and 22,000 contacts, 300 of them
-- with a private chat: enough chats that the old contacts query costs about what it cost on the archive in
-- cli-core #3900 (1.5 s a word).
PRAGMA foreign_keys = OFF;
BEGIN;
UPDATE chats SET external_id = (
  SELECT i.external_id FROM messages m JOIN identities i ON i.id = m.sender_identity_id
  WHERE m.chat_id = chats.id AND m.outgoing = 0 LIMIT 1)
WHERE kind = 'dialog' AND account_id = (SELECT id FROM accounts WHERE provider = 'telegram');

CREATE TEMP TABLE names (first TEXT, last TEXT);
WITH RECURSIVE n(i) AS (SELECT 0 UNION ALL SELECT i + 1 FROM n WHERE i < 21999),
firsts(j) AS (SELECT json('["Anna","Maria","Elena","Olga","Irina","Svetlana","Natalia","Tatiana","Ekaterina","Julia","Daria","Polina","Sofia","Alice","Victoria","Ksenia","Vera","Nina","Lena","Masha","Ivan","Petr","Sergey","Alexey","Dmitry","Andrey","Mikhail","Nikolay","Pavel","Roman","Oleg","Igor","Denis","Kirill","Maxim","Artem","Egor","Gleb","Boris","Fedor","John","James","Robert","Michael","William","David","Richard","Thomas","Charles","Daniel","Анна","Мария","Елена","Ольга","Ирина","Светлана","Наталья","Татьяна","Екатерина","Юлия","Дарья","Полина","Маша","Иван","Сергей","Алексей","Дмитрий","Андрей","Михаил","Павел","Олег","Игорь","Денис","Максим","Борис"]')),
lasts(j) AS (SELECT json('["Ivanov","Petrov","Sidorov","Smirnov","Kuznetsov","Popov","Vasiliev","Sokolov","Mikhailov","Novikov","Fedorov","Morozov","Volkov","Alekseev","Lebedev","Semenov","Egorov","Pavlov","Kozlov","Stepanov","Smith","Johnson","Williams","Brown","Jones","Garcia","Miller","Davis","Wilson","Anderson","Taylor","Moore","Jackson","Martin","Lee","White","Harris","Clark","Lewis","Robinson","Иванов","Петров","Сидоров","Смирнов","Кузнецов","Попов","Соколов","Новиков","Федоров","Морозов","Волков","Лебедев","Павлов","Козлов","Орлов","Макаров","Никитин","Захаров","Зайцев","Борисов"]'))
INSERT INTO identities (provider, external_id, name, created_at, updated_at)
SELECT 'telegram', CAST(7000000000 + i AS TEXT),
  json_extract(firsts.j, '$[' || (i % json_array_length(firsts.j)) || ']') || ' ' ||
  json_extract(lasts.j, '$[' || ((i / json_array_length(firsts.j)) % json_array_length(lasts.j)) || ']'),
  1796476625265, 1796476625265
FROM n, firsts, lasts;

INSERT INTO account_identities (account_id, identity_id, created_at, updated_at)
SELECT a.id, i.id, 1796476625265, 1796476625265 FROM identities i, accounts a
WHERE a.provider = 'telegram' AND i.provider = 'telegram'
  AND CAST(i.external_id AS INTEGER) BETWEEN 7000000000 AND 7000021999;

INSERT INTO chats (account_id, external_id, kind, title, last_message_at, updated_at, created_at)
SELECT a.id, i.external_id, 'dialog', i.name, 1760000000000 + (CAST(i.external_id AS INTEGER) - 7000000000) * 3600000,
  1796476625265, 1796476625265
FROM identities i, accounts a
WHERE a.provider = 'telegram' AND i.provider = 'telegram' AND CAST(i.external_id AS INTEGER) BETWEEN 7000000000 AND 7000000299;
COMMIT;
SELECT 'identities', count(*) FROM identities;
SELECT 'telegram dialogs', count(*) FROM chats c JOIN accounts a ON a.id = c.account_id WHERE a.provider = 'telegram' AND c.kind = 'dialog';
SELECT 'chat_members of telegram', count(*) FROM chat_members m JOIN chats c ON c.id = m.chat_id JOIN accounts a ON a.id = c.account_id WHERE a.provider = 'telegram';
