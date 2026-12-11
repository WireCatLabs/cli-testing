// A big public job group for the `later:` gate: job posts, each followed by an advert from someone else, a few
// replies and a poster going on, and one private chat where the next message is the answer.
//
//   node fixture.ts <cli-core dir with dist/> <store.db> [--no-count]
//
// Every name, handle and text is invented. Nothing here reads a real account or store.
import { join } from "node:path"

const [root, path, count] = process.argv.slice(2)
if (!root || !path) throw new Error("usage: node fixture.ts <cli-core dir> <store.db> [--no-count]")
// A supergroup's member count is mostly not stored: `--no-count` builds the group as one.
const unsized = count === "--no-count"
const { openStore } = await import(join(root, "dist/store/index.js"))

const account = { provider: "telegram", account: "100" }
const OWNER = "100"
const POSTS = [
  "Ищу дизайнера для лендинга онлайн-школы, бюджет до 40 000 ₽, пишите в личку с портфолио",
  "Ищу дизайнера интерфейсов на мобильное приложение доставки, удалённо, 2-3 месяца",
  "Ищу дизайнера презентаций на разовый проект, 15 слайдов, срок неделя",
  "Ищу дизайнера упаковки для линейки чая, нужен опыт с типографией",
  "Ищу дизайнера для карточек товаров на маркетплейс, 30 карточек в месяц",
]
const ADS = [
  "Делаю сайты на Tilda под ключ от 15 000 ₽, сроки от 3 дней, портфолио в профиле, пишите!",
  "Таргетолог с опытом 5 лет, настрою рекламу ВК и Telegram Ads, первые лиды через 3 дня",
  "Курс по Figma со скидкой 50% только до пятницы, переходите по ссылке и забирайте бонусы",
  "SMM под ключ: контент-план, сторис, рилсы, от 20 000 ₽ в месяц, кейсы в канале",
  "Копирайтер, тексты для лендингов и рассылок, первое задание бесплатно",
]
const at = (day: number, minute: number) => new Date(Date.UTC(2026, 10, 1 + day, 9, minute)).toISOString()
const message = (chatId: string, id: number, timestamp: string, sender: string, text: string, more = {}) => ({
  id: String(id),
  chatId,
  senderId: sender,
  senderName: sender === OWNER ? "Me" : `Участник ${sender}`,
  senderUsername: sender === OWNER ? undefined : `member_${sender}`,
  timestamp,
  editedAt: null,
  text,
  outgoing: sender === OWNER,
  attachments: [],
  replyTo: null,
  forwardedFrom: null,
  reactions: null,
  ...more,
})

const group: unknown[] = []
let id = 1000
for (let n = 0; n < 40; n += 1) {
  const poster = String(5000 + n)
  const post = id++
  const minute = n >= 28 ? 30 : 0
  group.push(message("-1001", post, at(n % 28, minute), poster, POSTS[n % POSTS.length] as string))
  const next = at(n % 28, minute + 2)
  // Every fifth post gets a reply, every seventh its poster's own next line; the rest an advert from someone else.
  if (n % 5 === 0)
    group.push(
      message("-1001", id++, next, String(7000 + n), "Отправил вам портфолио в личку", { replyToId: String(post) }),
    )
  else if (n % 7 === 0) group.push(message("-1001", id++, next, poster, "Бюджет обсуждаем, срок можно сдвинуть"))
  else group.push(message("-1001", id++, next, String(9000 + n), `${ADS[n % ADS.length]} @seller_${n}`))
}

const store = await openStore({ path })
await store.accounts.saveAccount(account, { name: "fixture" })
await store.chats.saveChats(account, [
  {
    id: "-1001",
    title: "Фриланс: дизайн и маркетинг",
    kind: "group",
    unreadCount: 0,
    lastMessageAt: null,
    participantsCount: unsized ? null : 48_000,
  },
  { id: "42", title: "Аня", kind: "dialog", unreadCount: 0, lastMessageAt: null, participantsCount: 2 },
])
await store.messages.saveMessages(account, "-1001", group, { via: "history" })
await store.messages.saveMessages(
  account,
  "42",
  [
    message("42", 1, at(3, 0), OWNER, "Ищу дизайнера для сайта студии, посоветуешь кого-нибудь?"),
    message("42", 2, at(3, 5), "42", "Да, напиши Оле, @olya_design, она делала нам лендинг"),
  ],
  { via: "history" },
)
await store.searchIndex.fillSearchIndex({})
await store.close()
process.stdout.write(`${group.length + 2} messages in ${path}\n`)
