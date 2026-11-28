# Install Cambium (Agent & Human Setup Guide)

If you are a coding agent asked to set up Cambium on this machine, follow these
steps in order. Do not overwrite existing user config files without preserving
their current settings.

## 1. Check prerequisites

Verify Git 2.36+ and Go 1.23+ are available:

```bash
git --version   # need 2.36+
go version      # need 1.23+
```

If Go is not installed, check the
[GitHub Releases](https://github.com/nbardy/cambium/releases) page for prebuilt
`darwin`/`linux` (`arm64`/`amd64`) binaries.

## 2. Install `cambium` (and optional `git-cambium` alias)

```bash
go install github.com/nbardy/cambium/cmd/cambium@latest
```

Make sure `$(go env GOPATH)/bin` is on `$PATH`, then verify:

```bash
cambium --version
```

**Optional `git cambium` subcommand:** Git dispatches `git cambium ...` by
looking for a binary named `git-cambium` on `$PATH`. You do not need a second
build — a symlink to `cambium` is enough (or `go install github.com/nbardy/cambium/cmd/git-cambium@latest`):

```bash
BIN_DIR="$(dirname "$(command -v cambium)")"
ln -sf "$BIN_DIR/cambium" "$BIN_DIR/git-cambium"
git cambium --version
```

## 3. Configure a default workspace root

Create `~/.config/cambium/config.toml` if it does not already exist so
`cambium add -b <branch> --name <name>` needs no explicit path and worktrees
stay outside `/tmp` (where OS temp cleanup can delete them):

```toml
workspace_root = "~/git/_wt"
repos_root = "~/git"
```

If `~/.config/cambium/config.toml` already exists, preserve its existing keys
and only add `workspace_root` if unset.

## 4. Add worktree rules to `AGENTS.md` / `CLAUDE.md`

Append the following concise section to the repository's `AGENTS.md` (and/or the
user's global `~/.codex/AGENTS.md` or `~/.claude/CLAUDE.md` if they manage
global agent instructions):

```markdown
## Worktrees (`cambium`)
- Create isolated agent worktrees with `cambium add -b <branch> --name <name> --ephemeral` (or `git cambium add ...`).
- Inspect active worktrees with `cambium status --all`.
- When done, preserve deliverables and remove the worktree with `cambium remove <name>` (guarded by default: refuses dirty, unpushed, or in-use trees and saves a recoverable `removed/*` checkpoint).
- Bound unused caches with `cambium maintain --all-repos --caches-only --max-unused-bytes 2GiB`.
- Never delete `.git/cambium` manually; use `cambium prune` or `cambium maintain`.
```

## 5. Optional: wire up native agent hooks

If this machine uses **Claude Code** or **Codex**, clone or copy the adapter
script from `integrations/` in this repository:

- **Claude Code:** Configure `WorktreeCreate` and `WorktreeRemove` hooks to call
  `integrations/claude-worktree-hook` (requires `jq`).
- **Codex:** Set `export CODEX_WORKTREE_COMMAND=/path/to/integrations/codex-worktree-command`
  in the shell profile (for Codex builds with `CODEX_WORKTREE_COMMAND` support).

## 6. Optional: per-repo `.cambium.toml`

In repositories with large regenerable output directories (`runs/`, `out/`,
`dist/`), add a `.cambium.toml` so agent worktrees skip them and auto-sweep
merged worktrees and stale caches:

```toml
version = 1

[settings]
require_cow = true
prune_merged_on_add = true

[[path]]
path = "out"
policy = "skip"
```

Rust repositories with a committed `Cargo.lock` get `cargo-deps` `target/`
seeding automatically on CoW filesystems — run `cambium seed warm target` once
to warm the third-party dependency seed.

## 7. Verify installation

```bash
cambium --version
cambium status --all
cambium maintain --all-repos --caches-only --dry-run
```

Report the installed version, binary path, and which config / `AGENTS.md` files
were updated.
