# Label guide (frozen before any model saw the data)

Every message gets three binary labels and, in large groups and channels, one content type.

## spam (S)

Unsolicited advertising, promo, scam or mass marketing the user did not ask for as a transaction.
- Yes: brand promo mail and promo pushes, "earn from home" offers, crypto signals, a stranger selling something in a
  group, a channel's paid ad post ("реклама"), a personal-looking message that pushes a product or a referral link.
- No: a transactional notice (order shipped, card charged, lesson reminder), a friend recommending a thing with no
  selling, a channel's normal news post, an event announcement by the group's own organisers.

## bot (B)

The text was produced by an automated system or a template, whoever posted it.
- Yes: bank and delivery notices, OTP codes, newsletters, auto-replies, captcha and welcome bots, CI alerts, a bot
  message a person forwarded.
- No: anything a person typed, even a formal one; a channel post written by its author.

## remember (R) — scored only in 1-1 chats, small groups, mail and service/bot DMs

The message holds something the user could later ask an agent about: a fact, a decision, a date or time, an amount,
an address, an agreement, a booking or order code, a deadline, a promise.
- Yes: "ок, в 7" when it fixes a meeting time; "перевёл 12 000 за аренду"; a delivery notice with the pickup point
  and code; a bill with a due date; a flight booking.
- No: greetings, reactions, chatter, jokes, OTP codes (short-lived), promo, routine small card purchases.
- In large groups and channels R is not scored (left empty).

## content — only large groups and channels, one per message

- `event`: an announcement of something at a date or place (meetup, webinar, schedule change, sale with a date is
  still `ad` if it sells).
- `fact`: a concrete fact, update, rule or decision stated in the discussion, not as a reply to a question.
- `qa`: a question, or a reply that answers someone's question.
- `ad`: advertising or promo (also S=1).
- `chatter`: greetings, jokes, reactions, off-topic talk.
