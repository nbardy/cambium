# Cambium and the existing workspace baselines

Cambium is not intended to beat every tool at every workload. Its design target
is a specific combination:

```text
real linked Git worktrees
+
native copy-on-write tracked files
+
branch-correct ignored environments
+
speculative dirty-state checkpoints
+
crash-safe agent lifecycle
```

This document separates **implemented semantics** from **performance claims**.
The latter require the published benchmark matrix on the target filesystem.

## Summary

| Tool | Git model | Working-file strategy | Ignored environment & Cargo seeds | Guarded remove & dirty forks | Live I/O |
|---|---|---|---|---|---|
| Git worktree | One shared repository | Normal checkout | Absent | Basic (no recovery checkpoint) | Native |
| simgit | One shared repository | Immutable CoW baseline | Not its main scope | No | Native on macOS/reflink Linux; overlay fallback on other Linux filesystems |
| cow | Independent repo clone by default | Whole-directory APFS/reflink clone | Whole live tree plus special handling | No | Native |
| ArtifactFS | Git-backed mounted view | Lazy blob hydration | Writable overlay | Mount overlay | FUSE daemon |
| EdenFS/Sapling | Virtual source filesystem | Lazy materialization | Overlay/materialized state | SCM-specific | Virtual filesystem |
| **Cambium v1.0** | **One shared repository** | **CoW baseline or Git fallback** | **Declared policies + Rust `cargo-deps` seeds** | **13 typed guards, `removed/*` checkpoints, hidden forks** | **Native** |

## Plain Git worktrees

Git supplies the semantic foundation Cambium deliberately preserves:

- one common object database and repository-level refs;
- separate `HEAD`, index, and administrative state per linked worktree;
- ordinary branch, diff, merge, rebase, push, and cleanup behavior.

A normal `git worktree add` checks out tracked files into the new path and does
not copy ignored state such as `node_modules`, `.venv`, or `target`.

### Git is better when

- disk and dependency setup are unimportant;
- the simplest, most established behavior is preferred;
- no speculative environment/checkpoint layer is needed.

### Cambium adds

- custom materialization through `git worktree add --no-checkout`;
- native CoW source sharing when supported;
- prepared ignored paths;
- durable create/remove recovery;
- hidden dirty-state roots.

Every Cambium execution workspace remains a normal Git worktree.

## simgit

[simgit](https://github.com/abendrothj/simgit) is the closest baseline for
Cambium's tracked-source path. It creates real linked worktrees from an
immutable baseline using APFS clones or Linux reflinks. On Linux filesystems
without reflinks it can use `fuse-overlayfs`. Its public benchmark demonstrates
large physical-disk savings for multiple APFS worktrees, while also reporting a
higher cold-creation cost than normal worktrees.

### simgit is better today at

- a narrow and understandable CoW-worktree promise;
- published APFS evidence;
- Linux non-reflink disk sharing through an overlay fallback;
- lower conceptual and implementation surface.

### Cambium differs

Cambium adds branch-correct ignored-environment receipts, Rust `cargo-deps`
third-party compilation seeds (`seed warm` / harvest-on-remove), guarded
removals with 13 typed refusal reasons and automatic `removed/*` recovery
checkpoints, filesystem-lock `in-use` detection, multi-repo cache budgets
(`maintain --all-repos --caches-only --max-unused-bytes`), and Claude Code /
Codex hooks.

On our 2026-11-28 macOS Apple Silicon APFS benchmark (8 worktrees, 1,000 tracked
+ 500 dep files × 64 KiB each), Cambium used **65.0 MiB** physical APFS disk
with **8/8 environments materialized** (versus **67.7 MiB** for `simgit` with
0/8 environments and **764.1 MiB** for `git worktree` + env copy), and ran first
`git status` across all 8 worktrees in **0.39s** (versus **0.50s** for `simgit`
and **3.42s** for `git` + env copy). Raw JSON:
[`docs/benchmark-results/2026-11-28-darwin-arm64/benchmark-apfs.json`](docs/benchmark-results/2026-11-28-darwin-arm64/benchmark-apfs.json).

## cow

[cow](https://github.com/joeinnes/cow) optimizes a different primitive: clone a
ready development directory extremely quickly with APFS `clonefile`. Its default
pasture includes source, `.git`, dependencies, caches, and other live files,
then applies cleanup and package-manager-oriented handling. It also has mature
CLI ergonomics, migration, statistics, and MCP support.

### cow is better today at

- instant whole-directory Mac environments;
- polished package-manager and shell ergonomics;
- existing workspace migration;
- MCP integration;
- a mature local workflow around APFS directory clones.

### Cambium differs

- Cambium's default is a real linked worktree in one Git repository, not an
  independent cloned repository.
- Cambium does not indiscriminately copy `.env`, databases, sockets, PID files,
  or arbitrary ignored state.
- Environment compatibility derives from target-tree input object IDs and
  explicit policies rather than only from whatever happens to be present in a
  source directory.
- Cambium can checkpoint and fork dirty source through hidden Git roots.

The tradeoff is extra receipt/lifecycle machinery and, currently, less polished
Mac UX than cow.

## ArtifactFS

[ArtifactFS](https://github.com/cloudflare/artifact-fs) is a Git-backed FUSE
filesystem. It presents a repository quickly, hydrates blobs on demand, and
stores writes in an overlay. It is valuable when a repository is remote or very
large and an agent will read only a small portion of it.

### ArtifactFS is better when

- initial clone/download latency dominates;
- the working set is sparse;
- containers or remote sandboxes need a tree before all blobs arrive;
- a FUSE daemon is acceptable.

### Cambium is better suited when

- the repository is already local;
- agents repeatedly run Git status, search, builds, indexing, and file watches;
- ordinary native-file compatibility is the priority;
- no mount or daemon should remain in the I/O path.

ArtifactFS is an optional alternative for a different workload, not a library
Cambium needs to fork.

## EdenFS and Sapling

[EdenFS/Sapling](https://github.com/facebook/sapling) is the industrial
reference for virtualized working copies at monorepo scale. It can avoid eager
namespace/content materialization and is backed by years of production work,
but it is a much larger SCM/filesystem system than Cambium's local Git-focused
scope.

Cambium borrows the lesson that lazy namespaces can win at extreme scale, but
it does not inherit the implementation or operational burden before a real
benchmark proves native CoW worktrees insufficient.

## Full clones and containers

A full Git clone provides strong repository independence but duplicates more
Git data and requires explicit synchronization. Containers add process and
runtime isolation but are heavier than needed when the only requirement is a
separate working directory.

Cambium is not a security sandbox. It can be used *inside* a container or VM
when untrusted execution needs a real isolation boundary.

## What is uniquely useful about Cambium

Cambium's differentiator is not APFS alone. APFS already supplies the physical
copy-on-write primitive. The combination is:

1. Git remains the source/history authority.
2. Cambium registers standard linked worktrees.
3. APFS/reflinks share materialized tracked bytes.
4. Generic path policies handle only declared ignored state.
5. Target Git blobs produce branch-correct environment receipts.
6. Hidden Git roots make dirty source states persistent and forkable.
7. Operation journals and locks make agent lifecycle recoverable.

No other baseline above currently advertises that exact combination.

## Evidence status

Implemented, tested, and measured on macOS Apple Silicon (APFS) and Linux (ext4/overlayfs):

- **APFS 8-worktree disk & status (`2026-11-28`, darwin/arm64):** `cambium-auto`
  used **65.0 MiB** physical disk with 8/8 environments materialized vs **764.1 MiB**
  for `git + env copy` (**11.8× less**) and **67.7 MiB** for `simgit` (0/8 envs);
  first `git status` across 8 worktrees was **0.39s** vs **3.42s** (**8.7× faster**).
- **Rust `cargo-deps` seeding (`2026-11-28`, darwin/arm64, 167-crate workspace):**
  cold `git worktree` + `cargo build --offline` took **176.3s** (118 crates) and
  **693.7 MiB**; Cambium `cargo-deps` seeded worktree took **31.1s** (15 local
  crates; 103 third-party deps reused) and **201.6 MiB** exact APFS exclusive
  bytes (**5.7× faster**, **3.4× less disk**).
- **Linux fallback & cache-retention evidence:** recorded under
  [`docs/benchmark-results/`](docs/benchmark-results/).

Still open for future comparison passes:

- side-by-side macOS measurement with `cow` installed on the same host;
- large monorepo (100k+ file) APFS comparison.

See [docs/VALIDATION.md](docs/VALIDATION.md) and [`docs/charts/apfs-benchmarks.svg`](docs/charts/apfs-benchmarks.svg).
