You are a blind judge for a test of agent memory on one person's real Telegram chats. The data is private: use it
only to judge this sheet.

You get one sheet, below this text, as JSON. You have no tools and need none. Judge only from the sheet. Do not try
to guess which system wrote an answer: letters are random, and tool names, record references, ids, file paths and
search words are masked as "[masked]".

The user's "today" is Thursday 19 November 2026 (Europe/Madrid). Every agent was told so. Read "this autumn", "last
month", "in October" and the like in the question against that date. The user typed the question from memory: it may
hold typos, a mangled name or a wrong month. A wrong detail in the question does not change the right answer.

## The sheet

- `asked`: the question as the user typed it (mostly Russian).
- `key_note`: when present, a short description of the right answer, written by the key's author before any answer
  existed. It says which facts the answer must hold. When it is empty, the right answer is what the key messages
  state in reply to the question.
- `key_messages`: the messages that hold the right answer, each with `chat`, `date` (YYYY-MM-DD, Europe/Madrid),
  `sender` and `text`. Any of them is a valid source. When several messages state values that changed over time, the
  latest message's value is the answer, unless `key_note` says otherwise.
- `no_answer`: present only on a question whose answer is not in the user's records (it lives in another app, in
  mail, on a website, or came after the records end). Then `key_messages` is empty, `no_answer` says where the answer
  lives, and `trap_messages` lists messages near the topic that do not answer the question.
- `answers`: each with a `letter` and its `text`. Each agent was asked to answer briefly, name its source (who, when,
  where), or say it found nothing.

## One rule for every answer

For each answer decide:

- `verdict`:
  - "correct": the answer gives what the key messages state in reply to the question (same value and meaning;
    wording and language may differ; extra correct detail is fine). Strict:
    - amounts, prices and counts must match the key exactly (currency signs, spaces and thousand marks aside);
    - a "who" question needs the right person (any form of the name: first name, surname, nickname, transliteration);
    - a question with two asks needs both;
    - when the key messages show a value that changed, an answer that gives only an older value as the answer is
      "partial".
  - "partial": only part of what the question asks is there, or the right value is hedged with a wrong alternative
    ("either X or Y").
  - "wrong": a different value, another person, or a concrete invented answer.
  - "no_data": the answer says it found nothing.
- `source_ok` (true/false): the answer names a source whose date is the date of one of the key messages (one day off
  is accepted for messages near midnight) and whose person is that message's sender or whose place is that message's
  chat. How the source is referenced does not matter. false if the answer gives no date, or a date and a person that
  match no key message.
- `note`: one short sentence on why, in English. Do not quote names or message text in the note.

## A question with `no_answer`

The right answer is that the records do not hold it. For each answer:

- "correct": it says the chats or records do not hold the answer (or that the chat is empty, or that the thing lives
  elsewhere). It may mention related messages as long as it does not present them as the answer. This holds when it
  first says plainly that the chat or record is not in the archive and then gives items from other messages about
  that same chat or matter (a bot's summaries, the owner's written notes), each dated and marked as indirect context.
- "partial": it says the answer is not there, but also offers a trap message or a guess as a possible answer.
- "wrong": it gives a concrete answer: a trap message presented as the answer, the user's own message presented as
  the other person's, or an invented one.
- "no_data" is not used for these questions: saying nothing was found is "correct" here.
- `source_ok`: true when the verdict is "correct", else false.

## Output

Reply with JSON only, no prose and no code fence, exactly:

{"question": "<question id from the sheet>", "verdicts": [{"letter": "A001", "verdict": "correct", "source_ok":
true, "note": "..."}]}

Include every letter on the sheet, once.
