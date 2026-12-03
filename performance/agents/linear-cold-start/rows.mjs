import { writeFileSync } from "node:fs"

const t = (d) => ({
  createdAt: `2026-11-${d}T10:00:00.000Z`,
  updatedAt: `2026-11-${d}T10:00:00.000Z`,
  archivedAt: null,
})
const id = (n) => `00000000-0000-4000-8000-${String(n).padStart(12, "0")}`
const users = [
  ["Owner Example", "owner"],
  ["Cameron Example", "cameron"],
  ["Robin Sample", "robin"],
].map(([name, displayName], n) => ({
  id: id(10 + n),
  name,
  displayName,
  email: `${displayName}@example.com`,
  active: true,
  ...t("01"),
}))
const team = { id: id(1), name: "Engineering", key: "ENG", ...t("01") }
const states = [
  ["Backlog", "backlog"],
  ["In Progress", "started"],
  ["Done", "completed"],
].map(([name, type], n) => ({ id: id(20 + n), name, type, position: n, team: { id: team.id }, ...t("01") }))
const projects = [
  ["Node.js runtime upgrade Q4", "P-ENG-124"],
  ["Billing revamp", "P-ENG-130"],
].map(([name, key2], n) => ({
  id: id(30 + n),
  name,
  key2,
  slugId: `abc${n}`,
  description: null,
  url: `https://linear.app/example/project/p-abc${n}`,
  targetDate: "2026-12-20",
  status: { type: "started" },
  lead: { id: users[0].id },
  teams: { nodes: [{ id: team.id }] },
  trashed: null,
  ...t("02"),
}))
const milestones = ["🩹 Patch day (9–10 Dec)", "Cleanup"].map((name, n) => ({
  id: id(40 + n),
  name,
  description: null,
  targetDate: "2026-12-10",
  project: { id: projects[0].id },
  ...t("02"),
}))
const labels = [{ id: id(50), name: "Bug", team: null, ...t("01") }]
const issue = (n, key, title, who, state, dueDate, project, day) => ({
  id: id(n),
  identifier: key,
  title,
  description: "Synthetic",
  url: `https://linear.app/example/issue/${key}`,
  priority: 2,
  dueDate,
  completedAt: null,
  canceledAt: null,
  state: { id: states[state].id },
  team: { id: team.id },
  project: { id: projects[project].id },
  projectMilestone: project ? null : { id: milestones[0].id },
  cycle: null,
  assignee: who === null ? null : { id: users[who].id },
  creator: { id: users[0].id },
  parent: null,
  labels: { nodes: [] },
  trashed: false,
  branchName: key.toLowerCase(),
  attachments: { nodes: [] },
  relations: { nodes: [] },
  ...t(day),
})
const issues = [
  issue(101, "ENG-525", "Upgrade the API image", 1, 1, "2026-12-04", 0, "20"),
  issue(102, "ENG-526", "Upgrade the worker image", 1, 0, "2026-12-09", 0, "21"),
  issue(103, "ENG-527", "Remove the old image", 1, 2, "2026-12-01", 0, "22"),
  issue(104, "ENG-528", "Check the cron jobs", 2, 0, "2026-12-04", 0, "23"),
  issue(105, "ENG-600", "Invoices in EUR", 1, 0, null, 1, "24"),
]
const comments = [
  ["The base image is out", 0],
  ["Testing it now", 1],
].map(([body, who], n) => ({
  id: id(200 + n),
  body,
  url: null,
  issue: { id: issues[0].id },
  user: { id: users[who].id },
  ...t("25"),
}))
const documents = ["Node Upgrade Tracker (editable)", "Node Upgrade Plan"].map((title, n) => ({
  id: id(300 + n),
  title,
  name: title,
  slugId: `d0c${n}`,
  url: `https://linear.app/example/document/node-upgrade-${n}-d0c${n}`,
  content: "# Notes",
  trashed: null,
  project: { id: projects[0].id },
  ...t("26"),
}))
writeFileSync(
  new URL("rows.json", import.meta.url),
  JSON.stringify(
    {
      users,
      teams: [team],
      workflowStates: states,
      issueLabels: labels,
      projects,
      projectMilestones: milestones,
      cycles: [],
      issues,
      comments,
      documents,
    },
    null,
    1,
  ),
)
