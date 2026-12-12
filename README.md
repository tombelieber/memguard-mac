<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/assets/logo-light.svg">
    <img alt="memguard-mac" src="./docs/assets/logo-dark.svg" width="460">
  </picture>
</p>

<h3 align="center">Stop parallel AI agents from kernel-panicking your Apple Silicon Mac.</h3>
<p align="center">89 lines of stdlib Python &middot; zero background daemons &middot; atomic <code>flock</code> admission control &middot; exits <code>75</code> before swap storms start.</p>

<p align="center">
  <a href="#why-it-exists">Why it exists</a> &middot;
  <a href="https://tomtang3.ai/blog/memguard-mac/">Incident story</a> &middot;
  <a href="#quickstart">Quickstart</a> &middot;
  <a href="#how-it-works">How it works</a> &middot;
  <a href="#agent-integration">Agent integration</a> &middot;
  <a href="#limits-and-privacy">Limits &amp; privacy</a>
</p>

<p align="center">
  <a href="https://github.com/tombelieber/memguard-mac/stargazers"><img alt="GitHub Stars" src="https://img.shields.io/github/stars/tombelieber/memguard-mac?style=flat-square&color=16794B&logo=github&logoColor=white&label=Stars"></a>
  <img alt="Apple Silicon macOS" src="https://img.shields.io/badge/macOS-Apple%20Silicon%20arm64-14161B?style=flat-square&logo=apple&logoColor=white">
  <img alt="Python 3.9+ stdlib" src="https://img.shields.io/badge/Python-3.9%2B%20stdlib%20only-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="Zero Daemons" src="https://img.shields.io/badge/Idle%20Daemons-0-16794B?style=flat-square">
  <a href="./LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/License-MIT-E3B341?style=flat-square"></a>
</p>

<p align="center">
  <a href="https://github.com/tombelieber/memguard-mac/releases/download/v0.1.0/memguard-mac-demo.mp4"><img src="https://img.shields.io/badge/%E2%96%B6%EF%B8%8F%20Watch%20Demo-1080p%20with%20Sound-16794B?style=for-the-badge&labelColor=14161B" alt="Watch 1080p Demo" /></a>
  <a href="https://x.com/Tangwingho"><img alt="Follow @Tangwingho on X" src="https://img.shields.io/badge/X%20%40Tangwingho-000000?style=for-the-badge&logo=x&logoColor=white"></a>
  <a href="https://www.threads.com/@tomtang3.ai"><img alt="Follow @tomtang3.ai on Threads" src="https://img.shields.io/badge/Threads%20%40tomtang3.ai-101010?style=for-the-badge&logo=threads&logoColor=white"></a>
</p>

<p align="center">
  &#11088; <em>Star this repo if multiple local AI agents have ever turned your Mac into a space heater (or a kernel panic).</em>
</p>

<div align="center">
  <a href="https://github.com/tombelieber/memguard-mac/releases/download/v0.1.0/memguard-mac-demo.mp4">
    <img src="./docs/assets/demo-reel.gif" alt="memguard-mac live terminal demo: atomic reservation, exit 75 denial, and auto-reclaim" width="820" />
  </a>
</div>

<p align="center">
  <sub>Real CLI execution captured on a 128 GiB Apple Silicon Mac &middot; <a href="https://github.com/tombelieber/memguard-mac/releases/download/v0.1.0/memguard-mac-demo.mp4">Watch full 1080p MP4 with sound</a> &middot; <a href="./docs/assets/preview-strip.png">4-panel reel</a></sub>
</p>

---

## Why it exists

Even a **128 GB Apple Silicon Mac** can kernel-panic when multiple AI agents decide independently to load local models at the same time.

In the real 4:38 a.m. incident that prompted this tool ([full write-up on tomtang3.ai](https://tomtang3.ai/blog/memguard-mac/)), **5 parallel AI agents** spawned overlapping Python model jobs on a 128 GB Mac (severe memory pressure likely contributed to the stall, and one design flaw was clear regardless of the exact crash sequence):

| Observed metric | Incident value |
|---|---:|
| Physical Unified Memory | 128 GB |
| Concurrent AI agents | 5 |
| Combined Python memory footprint | ~214 GB (167% of RAM) |
| Largest single process | 87 GB |
| Memory compressor | 53 GB |
| System watchdog unresponsive | 92 s → kernel panic |

Checking free RAM inside each script does **not** solve this: five agents can all check free memory at `t = 0`, see plenty of headroom, and load weights simultaneously (a classic TOCTOU race).

```text
  Agent A ──┐
  Agent B ──┼──► ~/.memguard-mac/gate (atomic flock)
  Agent C ──┘          │
                       ├─► fits within 50% RAM budget ──► inherit job lock FD & launch
                       └─► exceeds budget or exclusive ──► exit 75 (EX_TEMPFAIL) immediately
```

---

## Why `memguard-mac`?

| Approach | Race-free across parallel agents | Idle background daemon | Root / entitlements | Safe when wrapper dies (`SIGKILL`) |
|---|---:|---:|---:|---:|
| **`memguard-mac`** | **Yes (`flock` gate)** | **0** | **No** | **Yes (child inherits lock FD)** |
| Check free RAM per script | No (TOCTOU race) | 0 | No | N/A |
| Always-on watcher / OOM killer | Reactive (after pressure hits) | Yes | Often | Depends on daemon |

---

## Quickstart

Requires native `arm64` Python 3.9+ on Apple Silicon macOS. Zero packages, zero admin access, zero login items.

```sh
git clone https://github.com/tombelieber/memguard-mac.git
cd memguard-mac

# 1. Inspect the shared budget (50% of physical RAM)
./memguard-mac status
# {"capacity_mib": 65536, "reserved_mib": 0, "available_mib": 65536, "jobs": 0, "exclusive": false}

# 2. Reserve memory for a foreground command
./memguard-mac run --mib 256 -- sleep 30
```

Run `./memguard-mac status` in another terminal while `sleep 30` is active to inspect live reservations.

### Realistic local AI workflow

Include model weights, KV cache, and temporary buffers in `--mib`. For example, on a **32 GiB Mac** (`capacity_mib = 16384`), running these two jobs concurrently will admit the first and deny the second with exit code `75`:

```sh
./memguard-mac run --mib 12288 -- python3 infer.py
./memguard-mac run --mib 6144  -- python3 embed.py
# Admission denied (12288/16384 MiB reserved, 6144 MiB requested, exclusive conflict=False)
# exit code: 75
```

### Exclusive jobs & allocator hints

- Pass **`--exclusive`** before `--` to require an empty budget and block all other wrapped jobs until completion.
- The child receives **`MEMGUARD_MAC_MIB`** in its environment so it can configure its own allocator or batch size.
- Normal child exit codes pass through unchanged (`128 + signal` on signal termination; `75` on admission denial).

---

## Agent integration

Give your coding agents or shell wrappers a clean backoff loop on exit code `75` (`EX_TEMPFAIL`):

```sh
until ./memguard-mac run --mib 16384 -- python3 eval_model.py; do
  code=$?
  [ "$code" -eq 75 ] || exit "$code"
  sleep 5
done
```

Or paste this one-line rule into your project `AGENTS.md` / `CLAUDE.md`:

```markdown
Wrap every heavy local model, embedding, or benchmark command with `memguard-mac run --mib <ESTIMATED_PEAK_MIB> -- <cmd>`. If exit code is `75`, wait and retry instead of spawning unguarded parallel processes.
```

---

## How it works

The entire implementation is **89 lines** in [`memguard-mac`](./memguard-mac):

1. **Capacity**: Reads physical memory once via `/usr/sbin/sysctl -n hw.memsize` and sets the shared budget to `50%` of physical RAM.
2. **Atomic gate**: Acquires an exclusive `fcntl.flock` on `~/.memguard-mac/gate` (directory permissions strictly validated as `0700`, non-symlink, owned by current UID).
3. **Liveness without daemons**: Each active reservation is a locked `job-*` file whose file descriptor is passed to the child via `subprocess.Popen(..., pass_fds=(ticket.fileno(),))`.
4. **Automatic kernel cleanup**: Both wrapper and child hold the lock descriptor; if the wrapper is killed, the child keeps the reservation until it exits. Once the last descriptor closes, the OS releases the lock and the next `memguard-mac` invocation unlinks the unlocked record.

Run the isolated CLI test suite (5 tests covering overlap, concurrent admission race, wrapper `SIGKILL` survival, exit pass-through, and invalid inputs):

```sh
python3 -B -m unittest -v
```

---

## Limits and privacy

- **Cooperative admission control**: `available_mib` means *unreserved budget*, not live free RAM. `memguard-mac` does not measure actual RSS, enforce hard OS allocator limits, or prevent a single mis-estimated job from OOMing.
- **Scope**: Other macOS users, other `HOME` directories, and unwrapped processes are outside the shared budget.
- **Zero telemetry or snooping**: No process scanning, no signals to other processes, no network calls, and no login items.
- **Descriptor inheritance**: Use trusted foreground commands sharing a common local `HOME`. Detached descendants can retain a reservation or lose it if they close inherited file descriptors; keep the wrapper alive for commands that close descriptors.
- **State directory**: `~/.memguard-mac` stores only the coordination `gate` file and randomly named `job-*` JSON files containing `[mib, exclusive]`. Leave this directory intact while wrapped jobs are running.

---

<p align="center">
  <a href="./LICENSE">MIT License</a> &middot; Built by Tom Tang (<a href="https://x.com/Tangwingho">X <code>@Tangwingho</code></a> &middot; <a href="https://www.threads.com/@tomtang3.ai">Threads <code>@tomtang3.ai</code></a> &middot; <a href="https://github.com/tombelieber">GitHub <code>@tombelieber</code></a>)
</p>
