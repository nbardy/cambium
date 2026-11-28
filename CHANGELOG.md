# Changelog

## 1.0.0 - guarded worktrees, Cargo seeds, lock-based use detection, and cache hygiene

First stable release, unifying `release/v0.10` onto `main`.

- **Filesystem-lock workspace-use detection.** `cambium run` and guarded removal use OS file locks to detect active workspaces cleanly without relying on fragile PID-only markers; unreadable or legacy markers report `in-use-unknown` and keep the workspace.
- **`maintain --caches-only` and `--max-unused-bytes`.** Prune unused baselines and environment layers across one or all registered repositories (`cambium maintain --all-repos --caches-only --max-unused-bytes 2GiB`) without reconciling or removing workspaces or branches.
- **Auto-prune stale caches on `add`.** Repositories with `prune_merged_on_add = true` now also run a best-effort prune of unused cache entries older than 24h during `cambium add`.
- **Reliable macOS test defaults.** `make test` and `make test-race` default to `-p 1 -parallel 1` to avoid macOS 15.5 XNU proc-table lock deadlocks under concurrent Git/APFS test packages.
- **Everything from v0.8–v0.10.1 promoted to `main`.** Guarded removals (13 typed refusal reasons + exit 3), `removed/*` recovery checkpoints, `unpushed` and submodule protection, `cargo-deps` seeding + `seed warm` / harvest-on-remove, multi-repo registry & `maintain --all-repos --exclude`, `--harvest` / `--salvage-ref`, `archive`, and Claude Code / Codex hooks.

## 0.10.1 - loud cold seeds, `seed warm`, harvest-on-remove, Rust cargo-deps default

- **Loud cold seeds.** `cambium add` and `cambium status` (text and `--json`) report when a seed rule cloned nothing, with a typed reason (`no_source_build`, capture failure, toolchain mismatch, etc.), and recover from incomplete layers without ever recording an unbacked `present: true` layer.
- **`cambium seed warm [PATH]`.** Builds third-party dependencies for the current `Cargo.lock`, toolchain, target triple, and profile in a scratch worktree and publishes the dependency-only seed layer independently of primary-checkout build state.
- **Harvest on remove.** `cambium remove` publishes dependency-only `target/` artifacts (never workspace crates) when removing a workspace whose lock/toolchain has no warm seed.
- **Rust default.** Repositories with `Cargo.lock` on CoW filesystems default `target` to `policy = "seed"` (`seed = "cargo-deps"`) unless an explicit `[[path]]` rule (such as `policy = "skip"`) overrides it.

## 0.10.0 - nothing unpushed is removed silently; protection; one registry

- **Unpushed work.** `remove`, `prune --merged`, `maintain`, `gc` and the sweep on `add` refuse (`unpushed`,
  exit 3) a workspace whose HEAD holds commits that no remote or other branch holds. `--salvage-ref REF`
  keeps them at REF and says so; `--force` is the explicit opt-out. Commits held by another branch or a
  remote-tracking ref are not "unpushed".
- **NAME lookup.** `path`, `inspect`, `remove`, `seed refresh` NAME find the workspace through a user-level
  registry of repositories (`~/.local/state/cambium/repositories`, written whenever Cambium runs in a
  repository; `$CAMBIUM_STATE_DIR` overrides), then `repos_root`. A miss names where it looked and how to fix it.
- **`prune --merged` works alone** (no `--older-than`); `--dry-run` applies the same guards as the real run.
- **Protection.** `protect = true` (repository) and `protected_repos` (user config) make `maintain`, `prune`
  and `gc` refuse a repository; `maintain --exclude PATH` (repeatable) is the per-run form for callers with
  dynamic policy.
- **`remove --harvest DIR --harvest-to DEST`** moves ignored files to an absolute rescue directory
  (`--harvest .` for the whole workspace); rebuildable dependency and compiler state stays behind.
- **`scrub_env`** setting: allow-listed child environment, hooks and fsmonitor disabled.
  Inherited `GIT_DIR`/`GIT_WORK_TREE`-style selectors never redirect Cambium.
- A detached HEAD (a review tree pinned to a commit) no longer reads as a changed branch: it is removable when its commit is held, refused as `unpushed` when not.
- The Claude Code hook and Codex command removals follow the same guard: a worktree holding a commit nothing else holds is kept (non-zero exit) until the commit is merged or pushed.
- `remove --dry-run NAME`: every guard, nothing changed.
- Test binaries and the test scripts never read the developer's config or registry.
- `scripts/wrapper-parity-test.sh` (run by `system-test.sh`): default workspace root, submodules and a real
  `cargo build` seed, with real commands.

## 0.9.0 - repo-level sweep settings

- `merge_target` and `prune_merged_on_add` settings: `maintain` and `add`/`create` sweep clean, idle
  workspaces already merged into the target, after a best-effort fetch.
- `submodules` setting: populate submodules from the invoking checkout on add; guarded drop on remove.
- `prune --merged` and `maintain` only remove **ephemeral** workspaces (others are reported as kept).

## 0.8.0 — wrapper behaviour moves into Cambium

Folds what the Keel, loft, cleanup_tools and Buddies wrapper scripts re-implemented
around `cambium` into the tool.

### Changed

- **`remove` is guarded by default.** A dirty, mid-operation, branch-moved or
  in-use workspace is refused (exit 3). `--force` is the only opt-out and it
  still refuses the primary checkout. `--safe` is accepted and means the
  default. `--json`, `--require-merged`, `--harvest` and `--salvage-ref` no
  longer need `--safe`.
- `add` and `create` print a summary without the "environment unverified" path
  list; `inspect` and `env explain` still show it.

### Fixed

- `remove NAME`, `path NAME` and `inspect NAME` work from any directory: the
  workspace is found by searching `repos_root`. A name in two repositories is
  an error that lists them.
- The primary checkout is never removable, never adoptable, and never reported
  as a removable workspace.
- `--older-than` / `-older-than`: help and docs use `--`; both spellings work.

### Added

- `prune --merged REF [--older-than D] [--delete-branch] [--dry-run]`: remove
  clean workspaces already in REF. Never removes a dirty, in-use or unmerged one.
- `maintain [--all-repos] [--merged REF]`: reconcile, forget missing records,
  prune idle caches, for this repository or every repository under `repos_root`.
- `status [--all]`: per workspace dirty paths, unpushed commits, merged,
  in-use, and exclusive bytes (APFS private size).
- In-use detection for remove, prune and maintain: a live process whose cwd is
  inside the workspace, a `cambium run` marker, or a held Cargo build lock.
- A per-user config (`~/.config/cambium/config.toml`, `$CAMBIUM_CONFIG`) with
  `workspace_root` (where `add` puts a workspace when PATH is omitted) and
  `repos_root` (default `~/git`). `workspace_root` is overridable in
  `.cambium.toml` and the clone-local config.
- `add [flags] [PATH [COMMIT]]`: PATH may be omitted when a root is configured.
- **Dependency seeds.** `policy = "seed"` with `seed = "cargo-deps"` starts a
  workspace's `target` from the compiled units of registry and git
  dependencies, from one seed per compiler release under
  `~/Library/Caches/cambium-seed/<rustc release>/` (`$CAMBIUM_SEED_ROOT`
  overrides). Workspace members' units never travel: cloning them makes Cargo
  report another checkout's crates Fresh. `cambium seed refresh [NAME]`
  publishes the seed from a built workspace; ports Keel's `seed.sh`/`seed.py`.
  A workspace that gets no seed records why (`dependency seed:` in `inspect`).
- **Checkpoint before remove.** Every removal (`remove`, `remove --force`,
  `prune --merged`, `maintain --merged`, `gc`, `run --cleanup`) first saves the
  workspace, untracked files included, as a hidden `removed/<name>-<time>`
  checkpoint; a refused removal keeps none. `cambium recover --removed` lists
  them and `cambium recover --removed [--path P] REF NAME` restores one.
  `maintain` expires them after 14 days.
- Live-use markers are documented in the README and covered by
  `TestRunRegistersAUseMarkerForItsChild`.

## 0.7.1 — cargo-target seeds grow with their source

### Fixed

- A `cargo-target` seed was captured once per receipt and never again, so
  third-party crates built afterwards (another profile, or a dependency version
  built after its lockfile bump was committed) compiled again in every new
  workspace. The seed is now captured again when the invoking workspace holds a
  third-party unit it lacks.
- A source whose declared inputs no longer match the receipt could mark a
  present cached payload absent. It now leaves the payload in place.

## 0.7.0 — share third-party Cargo build output between workspaces

### Added

- `policy = "cargo-target"` for a Cargo `target` directory. The layer keeps
  Cargo's compile cache and removes the freshness records of every package
  `Cargo.lock` lists without a `source`, plus incremental state, final
  binaries and anything else stored under `target`. A new workspace reuses
  third-party crates and rebuilds its own. A plain `seed` of `target` reuses
  local crates too, which runs code compiled in another checkout with that
  checkout's paths compiled in. The seed is not captured while a build holds
  Cargo's build lock. Measured on a 432-package workspace: 0 third-party
  crates recompiled, 66 seconds, 0.26 GiB of new disk for a 7.4 GiB build
  directory.

## 0.6.1 — forget workspaces whose worktree is gone

### Added

- `cambium forget [--dry-run] [--json] <NAME... | --missing>`: drops the
  record of a workspace whose worktree no longer exists. When another tool
  deletes a worktree, `remove`, `remove --force` and `gc` all refuse the
  record ("worktree ownership cannot be verified") because the receipt they
  verify was inside the deleted worktree. The record stayed `broken` and kept
  its baseline and layers referenced, so `prune` never released them (found
  2026-11-11: 14 such records in one repository held six baselines). `forget`
  deletes only the record, and only when the path does not exist, Git
  registers no worktree there, no worktree carries the workspace's receipt and
  no worktree is on its branch. It never deletes a directory, a Git
  registration or a branch.

### Fixed

- `integrations/claude-worktree-hook` read `.path` from the WorktreeRemove
  input; Claude Code sends `worktree_path`. Every removal exited 0 having
  removed nothing. It now removes the workspace, keeps one with uncommitted
  work (non-zero exit), and forgets the record when the directory is already
  gone.

## 0.6.0 — guarded removal and verified archiving

### Added

- `cambium remove --safe [--json] [--require-merged REF] [--harvest DIR]
  [--salvage-ref REF]`: a guard ladder (unreadable, in-progress,
  branch-changed, dirty, unmerged, salvage-failed, output-conflict,
  output-unreadable) that refuses with exit 3 and a typed JSON reason instead
  of deleting. `--salvage-ref` snapshots tracked + untracked files through a
  private index; `--harvest` moves git-ignored output to the primary checkout
  (ported from oompa after swarm 455987ea lost paid GPU run output,
  2026-10-24). `--safe` and `--force` are mutually exclusive.
- `cambium archive [--json] [--remote origin] BRANCH TAG`: tags the branch
  tip, pushes the tag, verifies it with `ls-remote`, then deletes the branch
  with compare-and-delete. Fails closed; idempotent on rerun.

## Unreleased (folded into 0.6.0) — workspace correctness and build evidence

### Fixed

- Resolve `HEAD` and other worktree-relative revisions in the invoking worktree
  instead of the common Git directory.
- Recovery skips active operations, rechecks state under the workspace and Git
  locks, and requires ownership evidence before destructive cleanup.
- Refuse dependency snapshots whose live declared inputs differ from the
  target receipt. Unvalidated copied dependencies no longer report ready.
- Upgrade a cached missing environment after dependencies become available.

### Added

- `environment_unverified` observations and explicit `cambium env validate`.
- Real-repository regressions for revision context, concurrent recovery, and
  npm dependency mismatch.
- A reproducible npm/Cargo workflow benchmark with source/dependency edits,
  verification, physical allocation observations, and cleanup/cache accounting.

### Changed

- Environment receipt format is version 6; older cache entries are not reused.
- Synthetic benchmark report schema is version 2. Its former
  `environment_ready` counter is now `environment_materialized`, because it
  checks copied fixture files rather than package-manager or build readiness.
- Readiness is explicitly a point-in-time result of declared policies and
  validators. Git workspace status and environment readiness are separate.

## 0.5.0 — transparent worktrees and generic environment receipts

### Added

- `git-cambium` and `git cambium add -b BRANCH PATH [COMMIT]`.
- Worktree `path`, `adopt`, and `reconcile` commands.
- Strict `.cambium.toml` path policy with target-tree resolution.
- `clone`, `seed`, `recreate`, `share`, `empty`, and `skip` policies.
- Branch-correct environment receipts based on Git blob identities.
- Generic built-in defaults for major JavaScript/TypeScript, Python, Rust,
  Clojure/ClojureScript, JVM, Go, and additional ecosystems.
- `cambium env explain` and `cambium env capture`.
- Composite speculative roots that retain environment receipt IDs.
- Explicit `allow_policy_commands` trust boundary.
- Git worktree adoption/reconciliation and moved-path recovery.
- Expanded ecosystem, policy, race, security, and system tests.
- Lean README, detailed comparison, configuration, policy, receipt, defaults,
  plan, and validation documents.

- Derived baselines: with CoW available, a new commit's baseline is cloned
  from the nearest ready baseline and only changed paths are rewritten
  (802 MB repository: 810 MB full checkout vs 10 MB for a 14-file diff).
  Each baseline records its `source` (`checkout` or `derived:<parent>`).

### Changed

- One configuration format: committed `.cambium.toml` (`[settings]` and
  `[[path]]`) plus clone-local `.git/cambium/config.toml` (`[settings]` only).
  `.cambium.json` and the `pattern`/`mode`/`fingerprint` aliases are gone.
- `allow_policy_commands` is rejected in committed config.
- Environment cache format is version 5.
- `.venv` and other Python environments default to `recreate`, never clone.
- Git's worktree registry is authoritative over Cambium's secondary metadata.
- Unknown ignored paths remain unmanaged instead of being copied implicitly.
- Built-in ecosystem support is filesystem-policy data, not package-manager
  parsing or dependency resolution.

### Fixed

- Target branches no longer inherit environments from incompatible lockfiles.
- Target branches resolve their own `.cambium.toml` instead of the primary
  checkout's policy.
- Cached built-in provenance cannot weaken a later custom-rule safety check.
- Metadata-only receipts can record later presence/validation observations.
- Recreate/share receipts no longer fail merely because they lack payload
  directories.
- Environment layers pinned by speculative roots survive cache pruning.
- Environment capture defaults to the workspace's own HEAD.

## 0.3.0 — Git-native speculative roots

- Dirty source checkpoints through a private Git index.
- Deterministic hidden root commits and aliases.
- Native root diff, fork, lineage, and GC.
- Rejected duplicate custom source CAS in favor of Git's Merkle DAG.

## 0.2.0 — native workspace control plane

- Real linked worktrees, CoW/fallback materializers, prepared layers, operation
  journals, locks, recovery, cache pruning, and comparative benchmarks.
