import { existsSync } from "node:fs"
import { StatementSync } from "node:sqlite"
import { describe, it } from "vitest"
import type { Chat } from "../domain/models.js"
import { type AccountKey, openStore } from "../store/store.js"
import { peopleNamed } from "./search-all-person.js"

const PATH = process.env.PERSON_BENCH_STORE
const account: AccountKey = { provider: "telegram", account: "100" }
const FIRST =
  "Anna Maria Elena Olga Irina Svetlana Natalia Tatiana Ekaterina Julia Daria Polina Sofia Alice Victoria Ksenia Vera Nina Lena Masha Ivan Petr Sergey Alexey Dmitry Andrey Mikhail Nikolay Pavel Roman Oleg Igor Denis Kirill Maxim Artem Egor Gleb Boris Fedor John James Robert Michael William David Richard Thomas Charles Daniel Matthew Mark Paul Steven Kevin Brian George Edward Ronald Timothy Анна Мария Елена Ольга Ирина Светлана Наталья Татьяна Екатерина Юлия Дарья Полина Софья Алиса Виктория Ксения Вера Нина Лена Маша Иван Петр Сергей Алексей Дмитрий Андрей Михаил Николай Павел Роман Олег Игорь Денис Кирилл Максим Артем Егор Глеб Борис Федор".split(
    " ",
  )
const LAST =
  "Ivanov Petrov Sidorov Smirnov Kuznetsov Popov Vasiliev Sokolov Mikhailov Novikov Fedorov Morozov Volkov Alekseev Lebedev Semenov Egorov Pavlov Kozlov Stepanov Nikolaev Orlov Andreev Makarov Nikitin Zakharov Zaitsev Soloviev Borisov Yakovlev Smith Johnson Williams Brown Jones Garcia Miller Davis Rodriguez Martinez Hernandez Lopez Gonzalez Wilson Anderson Thomas Taylor Moore Jackson Martin Lee Perez Thompson White Harris Sanchez Clark Ramirez Lewis Robinson Иванов Петров Сидоров Смирнов Кузнецов Попов Васильев Соколов Михайлов Новиков Федоров Морозов Волков Алексеев Лебедев Семенов Егоров Павлов Козлов Степанов Николаев Орлов Андреев Макаров Никитин Захаров Зайцев Соловьев Борисов Яковлев".split(
    " ",
  )

const IDENTITIES = Number(process.env.PERSON_BENCH_IDENTITIES ?? 22_000)
const DIALOGS = Number(process.env.PERSON_BENCH_DIALOGS ?? 3_000)
const ALIASES = 300

const build = async (path: string) => {
  const store = await openStore({ path })
  await store.accounts.saveAccount(account, { name: "bench" })
  const people = Array.from({ length: IDENTITIES }, (_, n) => ({
    id: String(1_000_000 + n),
    name: `${FIRST[n % FIRST.length]} ${LAST[Math.floor(n / FIRST.length) % LAST.length]}${n % 7 === 0 ? " Work" : ""}`,
  }))
  for (let at = 0; at < people.length; at += 2_000) await store.people.savePeople(account, people.slice(at, at + 2_000))
  const dialogs: Chat[] = people.slice(0, DIALOGS).map(({ id, name }, n) => ({
    id,
    title: name,
    kind: "dialog",
    unreadCount: 0,
    lastMessageAt: new Date(Date.parse("2026-01-01T00:00:00Z") + n * 3_600_000).toISOString(),
    participantsCount: null,
  }))
  for (let at = 0; at < dialogs.length; at += 1_000) await store.chats.saveChats(account, dialogs.slice(at, at + 1_000))
  for (let n = 0; n < ALIASES; n++) await store.people.setContactAlias(account, people[n * 7]?.id as string, `Alias ${n} Coach`)
  if (process.env.PERSON_BENCH_MEMBERS === "1")
    for (const { id } of dialogs) await store.roster.saveMembers(account, id, ["100", id])
  await store.people.refreshRecency(account)
  await store.close()
}

const QUESTIONS = [
  "когда Маша говорила про отпуск в Испании",
  "what did Sergey say about the apartment rent increase last spring",
  "Ivanov contract signed",
  "где мы договорились встретиться с Петровым в субботу вечером после работы",
  "Victoria birthday present ideas",
]

describe.runIf(PATH)("person lane bench", () => {
  it("times peopleNamed", async () => {
    if (!existsSync(PATH as string)) await build(PATH as string)
    const log: { sql: string; ms: number }[] = []
    const original = StatementSync.prototype.all
    StatementSync.prototype.all = function (this: StatementSync, ...args: unknown[]) {
      const started = performance.now()
      try {
        return (original as (...a: unknown[]) => unknown[]).apply(this, args)
      } finally {
        const ms = performance.now() - started
        if (ms > 5) log.push({ sql: this.sourceSQL, ms })
      }
    } as typeof original
    const store = await openStore({ path: PATH as string })
    try {
      for (const question of QUESTIONS) {
        const started = performance.now()
        const found = await peopleNamed(store, [account], question)
        const ms = performance.now() - started
        console.log(`${ms.toFixed(1)} ms ${found.map(({ name }) => name).join(", ")} <- ${question}`)
      }
    } finally {
      StatementSync.prototype.all = original
      await store.close()
    }
    for (const { sql, ms } of log.slice(0, 3)) console.log(`${ms.toFixed(1)} ms SQL: ${sql}`)
    console.log(`statements over 5 ms: ${log.length}`)
  }, 600_000)
})
