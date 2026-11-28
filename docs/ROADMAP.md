# Roadmap

## Shipped in v1.0.0

- [x] `git cambium add` with real linked-worktree registration and CoW baselines (APFS, btrfs, XFS).
- [x] Branch-correct `.cambium.toml` policy resolution (`clone`, `seed`, `recreate`, `share`, `empty`, `skip`).
- [x] Git-owned tracked/ignored safety boundary and explicit trust gate for policy commands.
- [x] Built-in defaults for major ecosystems, including Rust `cargo-deps` seeding, `seed warm`, and harvest-on-remove.
- [x] Guarded removals (13 typed refusal reasons, exit 3), filesystem-lock `in-use` detection, and automatic `removed/*` recovery checkpoints.
- [x] Multi-repo registry, `status --all`, `prune --merged`, `prune --max-unused-bytes`, `maintain --all-repos --caches-only --max-unused-bytes`, `archive`, and `prune_merged_on_add` sweeps.
- [x] Target-tree environment receipts and composite source/environment speculative checkpoints.
- [x] Worktree adoption, reconciliation, and Claude Code / Codex agent adapters.
- [x] Popular ecosystem, safety, race, recovery, wrapper-parity, and system fixtures.

## Post-v1.0: root operations and orchestration

- [ ] Config-level default cache budget (`max_unused_cache_bytes` in user/repo config).
- [ ] Three-way root merge through `git merge-tree` with explicit conflicts.
- [ ] Watcher/fsmonitor-assisted incremental checkpoints.
- [ ] MCP and/or JSON-RPC orchestration.
- [ ] Process-group cleanup, port allocation, resource accounting.
- [ ] Optional container/VM sandbox adapters.
- [ ] Shell completion, Homebrew tap, and richer review/landing flows.

## Environment distribution

- [ ] Optional remote transport for immutable clone/seed layers.
- [ ] Signed/trusted receipt metadata for shared teams.
- [ ] Toolchain-fingerprint hooks that remain generic and explicit.
- [x] Cache size budgets (`--max-unused-bytes`) and multi-repo cache pruning (`maintain --caches-only`).

## Native performance evidence

- [ ] Publish small-file, large-file, and real-monorepo APFS results against
  Git, simgit, and cow.
- [ ] Measure prepared index on/off.
- [ ] Compare recursive per-file clone with controlled root cloning of a private
  immutable baseline.
- [x] Add guarded real-repository benchmark mode with builds, edits, and cleanup.

## Optional filesystem and storage research

Do not build FSKit/FUSE merely because persistent namespaces are elegant. A
mounted backend or auxiliary prolly/chunk CAS must first beat the native/Git
path on a measured workload while preserving Git, build, search, watcher,
locking, crash, and portability behavior.
