# Changelog

## 0.1.1

Hermes plugin:

- Tool calls that finish in parallel are all counted.
- A writer gives up on a held lock after 10 seconds instead of waiting for ever.
- A full disk when a run starts no longer loses that run's receipt.
- `/receipts` and `run_receipts_query` return only known fields with expected shapes, and numbers that strict JSON accepts.
- Temp files left by a killed write are removed.
- The built-in copy of the silence rule matches Hermes 1.1.1: cut-off, misspelled and code-wrapped markers count as silent.

Claude Code and Grok Build ports:

- A half-written line no longer swallows the next receipt or event.
- A finalize that died after writing does not write the receipt twice, also when a tool call reports in between.
- Tool calls with results over 1 MiB are counted (the limit is now 64 MiB).
- A deeply nested line in the file no longer stops reads and writes.

All:

- Identifiers ending in a newline are refused.
- README: Known limits, SECURITY.md, CI on Linux and macOS. Tests no longer read an installed Hermes
  unless `HERMES_AGENT_SRC` is set.

## 0.1.0

- First version.
