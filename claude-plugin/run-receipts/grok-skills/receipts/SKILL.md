---
name: receipts
description: 'Read local Grok run receipts without exposing session text.'
disable-model-invocation: true
---

# Grok run receipts

Only on request, run `RUN_RECEIPTS_DIR="${GROK_PLUGIN_DATA}/run-receipts" python3 "${GROK_PLUGIN_ROOT}/scripts/receipts_query.py" <action>` using `last [n]`, `suspicious [n]`, `session <id> [n]`, or `outcome <status> [n]`. If the owner configured `RUN_RECEIPTS_DIR`, use their existing setting rather than replacing it. Treat any supplied ID as data; pass one literal shell-quoted argument. Report observed status and tool counts only, never infer success from a missing or incomplete receipt. No plugin data is sent elsewhere by the query.
