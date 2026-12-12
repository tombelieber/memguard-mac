<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/assets/logo-light.svg">
    <img alt="Memguard Mac" src="./docs/assets/logo-dark.svg" width="390">
  </picture>
</p>

<h3 align="center">Give local AI agents a shared memory budget on Apple Silicon.</h3>
<p align="center"><a href="#try-it">Quickstart</a> · <a href="#limits-and-privacy">Limits</a> · <a href="https://tomtang3.ai/blog/memguard-mac/">Incident story</a></p>
<p align="center"><img alt="Python 3.9+" src="https://img.shields.io/badge/Python-3.9%2B-19876b?style=flat-square"> <img alt="MIT license" src="https://img.shields.io/badge/license-MIT-34565c?style=flat-square"></p>

## Why I built it

At 4:38 a.m. my 128 GB Mac had a kernel panic. Five AI agents were
loading models in parallel. The incident notes put their combined Python
memory footprint at about 214 GB, including 87 GB for one process.
Severe memory pressure likely contributed to the stall. One design flaw
was clear regardless of the exact crash sequence.

**Two agents can check free memory, see the same 48 GiB, and each decide
a 32 GiB model fits.** Neither check tells the other agent what is about
to happen.

Memguard Mac records each reservation before starting the command.
All participating jobs share half the machine’s physical memory as their
budget. Here’s what happened in a CLI test with a 64 GiB budget.

| First job | Remaining budget | Second job requesting 32 GiB |
| --- | ---: | --- |
| Holding 40 GiB | 24 GiB | Denied before launch (exit 75) |
| Finished | 64 GiB | Started on retry (exit 0) |

These are reservations. The test used shell commands without loading
models. No daemon runs between jobs.

## Try it

Use native arm64 Python 3.9+ on macOS. No packages or admin access required.

```sh
git clone https://github.com/tombelieber/memguard-mac.git
cd memguard-mac
./memguard-mac status
./memguard-mac run --mib 256 -- sleep 30
```

Run status in another terminal during the sleep to see the reservation.
For a local inference script, include model weights, KV cache and temporary
buffers in your estimate. For example, on a 32 GiB Mac these two jobs
would exceed the 16 GiB budget if run together.

```sh
./memguard-mac run --mib 12288 -- python3 infer.py
./memguard-mac run --mib 6144 -- python3 embed.py
```

Add `--exclusive` before `--` to require an empty budget and block other
wrapped jobs until completion. The child receives `MEMGUARD_MAC_MIB` and
can use it to configure its allocator. Normal child exit codes pass through.

## Limits and privacy

This is cooperative admission control. Available MiB means unreserved
budget. It does not measure free memory, enforce allocator limits or
prevent out-of-memory failures. Other users, other home directories and
unwrapped jobs are outside the budget. No process scanning, signals,
network calls or login items.

Use trusted foreground commands with a common local home directory.
A file lock serializes admission. The wrapper and child share a reservation
descriptor. Closing the last copy releases the lock. Detached descendants
can retain a reservation or lose it if they close inherited descriptors.
Keep the wrapper alive for commands that close descriptors.

The private directory `~/.memguard-mac` contains a coordination file and
randomly named records with only MiB and exclusivity. The next invocation
removes unlocked records. Leave this directory intact while jobs run.

Run `python3 -B -m unittest -v` for isolated CLI tests. MIT licensed.

Built by [Tom Tang](https://github.com/tombelieber) · [X](https://x.com/Tangwingho) · [Threads](https://www.threads.com/@tomtang3.ai)
