-- docs/dev/CODE.md in WireCatLabs/cli-core at df585ecc1 (PR #3539): its first four sql blocks, the tables.
CREATE TABLE code_repositories (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id INTEGER NOT NULL REFERENCES accounts(id),
  provider TEXT NOT NULL,                 -- github, gitlab, gerrit, hg, svn, p4: the registry name
  external_id TEXT NOT NULL,              -- GitHub: the REST numeric id, as text
  node_id TEXT,                           -- GitHub's GraphQL id; the second provider id (WC-DATA-3)
  host TEXT NOT NULL,                     -- github.com, a GitHub Enterprise or GitLab host
  full_name TEXT NOT NULL,                -- org/app as the provider names it now
  full_name_folded TEXT NOT NULL,
  vcs TEXT NOT NULL,                      -- git, hg, svn, p4
  default_ref TEXT,                       -- refs/heads/main; a Subversion trunk path
  visibility TEXT,                        -- public, private, internal
  archived INTEGER NOT NULL DEFAULT 0,
  fork_of_external_id TEXT,
  description TEXT,
  normalized_text TEXT NOT NULL,          -- full name and description, for the word index
  language TEXT,
  license TEXT,
  url TEXT,
  external_created_at INTEGER,
  external_updated_at INTEGER,
  pushed_at INTEGER,
  scope_state TEXT NOT NULL DEFAULT 'active', -- active, inaccessible, out-of-scope
  scope_changed_at INTEGER,
  clone_head_external_id TEXT,            -- the linked clone's newest revision, as last read (plan 6.4)
  metadata TEXT CHECK (metadata IS NULL OR json_valid(metadata)), -- topics, the clone's path, provider extras
  seen_at INTEGER NOT NULL,
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  deleted_at INTEGER,
  UNIQUE (account_id, external_id)
);
CREATE INDEX code_repositories_by_name ON code_repositories (account_id, full_name_folded);

CREATE TABLE code_identities (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id INTEGER NOT NULL REFERENCES accounts(id),
  external_id TEXT NOT NULL,              -- the provider's user id; email:<address> or name:<name> for a signature only
  kind TEXT NOT NULL,                     -- user, bot, signature
  login TEXT,
  login_folded TEXT,
  name TEXT,
  email TEXT,                             -- lower case; a signature's address, or the public one the provider gives
  url TEXT,
  metadata TEXT CHECK (metadata IS NULL OR json_valid(metadata)),
  seen_at INTEGER NOT NULL,
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  UNIQUE (account_id, external_id)
);
CREATE INDEX code_identities_by_login ON code_identities (account_id, login_folded);
CREATE INDEX code_identities_by_email ON code_identities (email) WHERE email IS NOT NULL;

CREATE TABLE code_refs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id INTEGER NOT NULL REFERENCES accounts(id),
  repository_id INTEGER NOT NULL REFERENCES code_repositories(id),
  external_id TEXT NOT NULL,              -- the full name: refs/heads/main, refs/tags/v2.4, a branch path, a stream
  kind TEXT NOT NULL,                     -- branch, tag, bookmark, stream, label
  name TEXT NOT NULL,                     -- main, v2.4
  head_revision_external_id TEXT,
  head_revision_id INTEGER REFERENCES code_revisions(id), -- null while that revision is not stored
  seen_at INTEGER NOT NULL,
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  deleted_at INTEGER,                     -- the ref is gone at the source; its head history stays
  UNIQUE (repository_id, external_id)
);
CREATE INDEX code_refs_by_head ON code_refs (head_revision_id);

CREATE TABLE code_ref_heads (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ref_id INTEGER NOT NULL REFERENCES code_refs(id),
  revision_external_id TEXT NOT NULL,
  revision_id INTEGER REFERENCES code_revisions(id),
  observed_at INTEGER NOT NULL,           -- when a sync first saw this head; the provider has no such time
  ended_at INTEGER,                       -- when a sync saw the ref move on, or gone
  forced INTEGER,                         -- 1: the next head does not descend from this one; null: unknown yet
  created_at INTEGER NOT NULL
);
CREATE INDEX code_ref_heads_by_ref ON code_ref_heads (ref_id, observed_at DESC);
CREATE INDEX code_ref_heads_by_revision ON code_ref_heads (revision_id);

CREATE TABLE code_revisions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id INTEGER NOT NULL REFERENCES accounts(id),
  repository_id INTEGER NOT NULL REFERENCES code_repositories(id),
  external_id TEXT NOT NULL,              -- the full sha, lower case; an svn number or a p4 changelist, as text
  author_identity_id INTEGER REFERENCES code_identities(id),
  author_name TEXT,                       -- name and e-mail as written in the revision: provenance
  author_email TEXT,
  authored_at INTEGER,
  committer_identity_id INTEGER REFERENCES code_identities(id),
  committer_name TEXT,
  committer_email TEXT,
  committed_at INTEGER NOT NULL,
  title TEXT NOT NULL,                    -- the message's first line
  title_folded TEXT NOT NULL,
  body TEXT,                              -- the rest of the message
  normalized_text TEXT NOT NULL,
  additions INTEGER,
  deletions INTEGER,
  files_count INTEGER,
  files_state TEXT NOT NULL DEFAULT 'none', -- none, complete, truncated (the provider's cap)
  files_source TEXT,                      -- clone, provider
  generation INTEGER,                     -- corrected commit date (The commit graph); null: not computed yet
  agent TEXT,                             -- claude-code, codex, copilot, devin, cursor, other-bot; null: unknown
  agent_model TEXT,
  agent_evidence TEXT CHECK (agent_evidence IS NULL OR json_valid(agent_evidence)),
  unreachable_at INTEGER,                 -- a reachability check found no ref holding it (force-push)
  url TEXT,
  metadata TEXT CHECK (metadata IS NULL OR json_valid(metadata)), -- trailers, signature state
  seen_at INTEGER NOT NULL,
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  deleted_at INTEGER,
  UNIQUE (repository_id, external_id)
);
CREATE INDEX code_revisions_by_time ON code_revisions (repository_id, committed_at DESC);
CREATE INDEX code_revisions_by_author ON code_revisions (author_identity_id, committed_at);
CREATE INDEX code_revisions_by_committer ON code_revisions (committer_identity_id);
CREATE INDEX code_revisions_by_agent ON code_revisions (account_id, agent, committed_at) WHERE agent IS NOT NULL;

CREATE TABLE code_revision_parents (
  revision_id INTEGER NOT NULL REFERENCES code_revisions(id),  -- the child
  position INTEGER NOT NULL,              -- 0 the first parent
  repository_id INTEGER NOT NULL REFERENCES code_repositories(id),
  parent_external_id TEXT NOT NULL,
  parent_id INTEGER REFERENCES code_revisions(id),             -- null until the parent is stored
  PRIMARY KEY (revision_id, position)
);
CREATE INDEX code_revision_parents_by_parent ON code_revision_parents (parent_id);
CREATE INDEX code_revision_parents_unresolved ON code_revision_parents (repository_id, parent_external_id)
  WHERE parent_id IS NULL;

CREATE TABLE code_revision_files (
  revision_id INTEGER NOT NULL REFERENCES code_revisions(id),
  position INTEGER NOT NULL,
  repository_id INTEGER NOT NULL REFERENCES code_repositories(id), -- copied, for the path index
  path TEXT NOT NULL,
  old_path TEXT,                          -- a rename's or copy's source
  status TEXT NOT NULL,                   -- added, modified, removed, renamed, copied, changed
  additions INTEGER,
  deletions INTEGER,
  committed_at INTEGER NOT NULL,          -- copied from the revision
  author_identity_id INTEGER REFERENCES code_identities(id), -- copied from the revision
  PRIMARY KEY (revision_id, position)
);
CREATE INDEX code_revision_files_by_path
  ON code_revision_files (repository_id, path, committed_at DESC, author_identity_id);
CREATE INDEX code_revision_files_by_author ON code_revision_files (author_identity_id);

CREATE TABLE code_changes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id INTEGER NOT NULL REFERENCES accounts(id),
  repository_id INTEGER NOT NULL REFERENCES code_repositories(id),
  external_id TEXT NOT NULL,              -- GitHub: the pull request's REST id
  node_id TEXT,
  number INTEGER NOT NULL,                -- #431; Gerrit's change number
  title TEXT NOT NULL,
  title_folded TEXT NOT NULL,
  body TEXT,
  normalized_text TEXT NOT NULL,
  state TEXT NOT NULL,                    -- open, closed, merged
  draft INTEGER NOT NULL DEFAULT 0,
  review_decision TEXT,                   -- approved, changes-requested, review-required; null: none given
  author_identity_id INTEGER REFERENCES code_identities(id),
  source_ref TEXT,                        -- the branch it comes from
  source_repository_external_id TEXT,     -- a fork's repository
  source_revision_external_id TEXT,       -- the head revision
  target_ref TEXT,
  target_revision_external_id TEXT,       -- the base revision
  merge_revision_external_id TEXT,        -- the merge, squash or rebase result on the target
  merged_by_identity_id INTEGER REFERENCES code_identities(id),
  external_created_at INTEGER NOT NULL,
  external_updated_at INTEGER NOT NULL,
  first_review_at INTEGER,
  approved_at INTEGER,
  merged_at INTEGER,
  closed_at INTEGER,
  additions INTEGER,
  deletions INTEGER,
  files_count INTEGER,
  files_state TEXT NOT NULL DEFAULT 'none',     -- none, complete, truncated (GitHub: 3,000 files)
  revisions_count INTEGER,
  revisions_state TEXT NOT NULL DEFAULT 'none', -- none, complete, truncated (GitHub: 250 commits)
  agent TEXT,
  agent_model TEXT,
  agent_evidence TEXT CHECK (agent_evidence IS NULL OR json_valid(agent_evidence)),
  url TEXT,
  metadata TEXT CHECK (metadata IS NULL OR json_valid(metadata)),
  seen_at INTEGER NOT NULL,
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  deleted_at INTEGER,
  UNIQUE (account_id, external_id),
  UNIQUE (repository_id, number)
);
CREATE INDEX code_changes_by_state ON code_changes (repository_id, state, external_updated_at DESC);
CREATE INDEX code_changes_by_author ON code_changes (author_identity_id, external_created_at);
CREATE INDEX code_changes_by_merger ON code_changes (merged_by_identity_id);
CREATE INDEX code_changes_by_agent ON code_changes (account_id, agent, external_created_at) WHERE agent IS NOT NULL;
CREATE INDEX code_changes_by_merged ON code_changes (account_id, merged_at) WHERE merged_at IS NOT NULL;
CREATE INDEX code_changes_by_merge_revision ON code_changes (repository_id, merge_revision_external_id)
  WHERE merge_revision_external_id IS NOT NULL;

CREATE TABLE code_change_files (
  change_id INTEGER NOT NULL REFERENCES code_changes(id),
  position INTEGER NOT NULL,
  repository_id INTEGER NOT NULL REFERENCES code_repositories(id),
  path TEXT NOT NULL,
  old_path TEXT,
  status TEXT NOT NULL,
  additions INTEGER,
  deletions INTEGER,
  PRIMARY KEY (change_id, position)
);
CREATE INDEX code_change_files_by_path ON code_change_files (repository_id, path, change_id);

CREATE TABLE code_change_revisions (
  change_id INTEGER NOT NULL REFERENCES code_changes(id),
  position INTEGER NOT NULL,              -- the change's order of its revisions
  repository_id INTEGER NOT NULL REFERENCES code_repositories(id),
  revision_external_id TEXT NOT NULL,
  revision_id INTEGER REFERENCES code_revisions(id),
  PRIMARY KEY (change_id, position)
);
CREATE INDEX code_change_revisions_by_sha ON code_change_revisions (repository_id, revision_external_id);
CREATE INDEX code_change_revisions_by_revision ON code_change_revisions (revision_id);

CREATE TABLE code_reviews (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id INTEGER NOT NULL REFERENCES accounts(id),
  change_id INTEGER NOT NULL REFERENCES code_changes(id),
  external_id TEXT NOT NULL,
  author_identity_id INTEGER REFERENCES code_identities(id),
  state TEXT NOT NULL,                    -- approved, changes-requested, commented, dismissed, pending
  body TEXT,
  normalized_text TEXT NOT NULL,
  revision_external_id TEXT,              -- the revision it was given on
  submitted_at INTEGER,
  url TEXT,
  metadata TEXT CHECK (metadata IS NULL OR json_valid(metadata)),
  seen_at INTEGER NOT NULL,
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  deleted_at INTEGER,
  UNIQUE (account_id, external_id)
);
CREATE INDEX code_reviews_by_change ON code_reviews (change_id, submitted_at);
CREATE INDEX code_reviews_by_author ON code_reviews (author_identity_id, submitted_at);

CREATE TABLE code_comments (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id INTEGER NOT NULL REFERENCES accounts(id),
  repository_id INTEGER NOT NULL REFERENCES code_repositories(id),
  external_id TEXT NOT NULL,
  commentable_type TEXT NOT NULL,         -- code_change, code_revision, code_release
  commentable_external_id TEXT NOT NULL,  -- the parent's id at the source, kept while it is not stored
  commentable_id INTEGER,                 -- the parent's row; null until it is stored
  review_id INTEGER REFERENCES code_reviews(id), -- a line comment submitted with a review
  thread_external_id TEXT,                -- the thread's first comment, or the provider's thread id
  reply_to_external_id TEXT,
  author_identity_id INTEGER REFERENCES code_identities(id),
  body TEXT NOT NULL,
  normalized_text TEXT NOT NULL,
  path TEXT,                              -- a line comment's file; the rest of the anchor follows
  side TEXT,                              -- left, right
  line INTEGER,
  start_line INTEGER,
  original_line INTEGER,
  revision_external_id TEXT,
  original_revision_external_id TEXT,
  outdated INTEGER,
  url TEXT,                               -- the comment's own anchor
  external_created_at INTEGER NOT NULL,
  external_updated_at INTEGER,
  metadata TEXT CHECK (metadata IS NULL OR json_valid(metadata)),
  seen_at INTEGER NOT NULL,
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  deleted_at INTEGER,
  UNIQUE (account_id, commentable_type, external_id)
);
CREATE INDEX code_comments_by_parent ON code_comments (commentable_type, commentable_id, external_created_at);
CREATE INDEX code_comments_unresolved ON code_comments (account_id, commentable_type, commentable_external_id)
  WHERE commentable_id IS NULL;
CREATE INDEX code_comments_by_review ON code_comments (review_id);
CREATE INDEX code_comments_by_path ON code_comments (repository_id, path, external_created_at) WHERE path IS NOT NULL;
CREATE INDEX code_comments_by_author ON code_comments (author_identity_id, external_created_at);

CREATE TABLE code_releases (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id INTEGER NOT NULL REFERENCES accounts(id),
  repository_id INTEGER NOT NULL REFERENCES code_repositories(id),
  external_id TEXT NOT NULL,
  tag_name TEXT NOT NULL,
  name TEXT,
  body TEXT,                              -- the notes
  normalized_text TEXT NOT NULL,
  target_revision_external_id TEXT,
  author_identity_id INTEGER REFERENCES code_identities(id),
  draft INTEGER NOT NULL DEFAULT 0,
  prerelease INTEGER NOT NULL DEFAULT 0,
  published_at INTEGER,
  external_created_at INTEGER,
  revisions_state TEXT NOT NULL DEFAULT 'none', -- none, complete, truncated: the compare with the release before
  url TEXT,
  metadata TEXT CHECK (metadata IS NULL OR json_valid(metadata)),
  seen_at INTEGER NOT NULL,
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  deleted_at INTEGER,
  UNIQUE (account_id, external_id)
);
CREATE INDEX code_releases_by_tag ON code_releases (repository_id, tag_name);
CREATE INDEX code_releases_by_time ON code_releases (repository_id, published_at DESC);
CREATE INDEX code_releases_by_author ON code_releases (author_identity_id);

CREATE TABLE code_relations (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id INTEGER NOT NULL REFERENCES accounts(id),
  kind TEXT NOT NULL,                     -- closes, duplicate-of, review-requested, contains, reverts, same-user
  from_type TEXT NOT NULL,                -- code_change, code_revision, code_release, code_comment, code_review
  from_id INTEGER NOT NULL,
  to_type TEXT NOT NULL,                  -- a code_* table, tracker_item, code_identity
  target_external_ref TEXT NOT NULL,      -- the target as the source named it (below)
  to_id INTEGER,                          -- null until the target is stored
  source TEXT NOT NULL,                   -- provider (the API said it), trailer, rule
  evidence TEXT,                          -- why a rule made it: "Revert \"…\"" title, This reverts commit <sha>
  external_created_at INTEGER,
  seen_at INTEGER NOT NULL,
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  deleted_at INTEGER,                     -- the provider stopped reporting it: a review request withdrawn
  UNIQUE (from_type, from_id, kind, to_type, target_external_ref)
);
CREATE INDEX code_relations_by_target ON code_relations (to_type, to_id, kind) WHERE to_id IS NOT NULL;
CREATE INDEX code_relations_unresolved ON code_relations (account_id, to_type, target_external_ref)
  WHERE to_id IS NULL;
