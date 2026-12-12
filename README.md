# Memguard Mac

Give foreground AI jobs a shared memory budget on Apple Silicon. Each job
declares its estimated peak before starting. If another job would put the
total over half of physical RAM, the new command exits with code 75
without launching. Nothing runs while idle.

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
