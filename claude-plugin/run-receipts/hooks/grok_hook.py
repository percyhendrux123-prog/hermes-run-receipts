#!/usr/bin/env python3
"""Observe native Grok lifecycle events without storing user or model text."""
import json
import os
from pathlib import Path
import sys

EVENTS = {'session_start': 'SessionStart', 'session_end': 'SessionEnd', 'post_tool_use': 'PostToolUse',
          'post_tool_use_failure': 'PostToolUseFailure', 'stop': 'Stop', 'stop_failure': 'StopFailure'}


def main():
    root = Path(os.environ.get('GROK_PLUGIN_ROOT') or os.environ['CLAUDE_PLUGIN_ROOT']).resolve(strict=True)
    if root != Path(__file__).resolve().parents[1]:
        return
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(root / 'scripts'))
    import receipts_core as core

    data = os.environ.get('GROK_PLUGIN_DATA') or os.environ['CLAUDE_PLUGIN_DATA']
    if not os.path.isabs(data):
        return
    base = os.environ.get('RUN_RECEIPTS_DIR') or os.path.join(data, 'run-receipts')
    base = os.path.expanduser(base)
    raw = sys.stdin.buffer.read(core.MAX_STDIN + 1)
    if len(raw) > core.MAX_STDIN:
        return
    event = json.loads(raw.decode('utf-8'))
    wire = event['hookEventName']
    kind = EVENTS.get(wire, wire)
    sid = event.get('sessionId')
    if kind not in EVENTS.values() or not isinstance(sid, str) or not sid or event.get('subagentType'):
        return
    if kind == 'SessionStart':
        if not event.get('agentType'):
            core.record_start(base, sid, event.get('source'))
    elif kind == 'SessionEnd':
        # SessionEnd closes the log; it does not attest successful final output.
        core.finalize(base, sid, core.time.time(), end_reason=event.get('reason'), stop_is_observation=True)
    elif kind in {'PostToolUse', 'PostToolUseFailure'}:
        core.record_tool(base, sid, event.get('toolName'), failed=kind == 'PostToolUseFailure')
    elif kind == 'StopFailure':
        core.record_stop_failure(base, sid, event.get('error'))
    elif event.get('reason') == 'end_turn' and isinstance(event.get('lastAssistantMessage'), str):
        core.record_stop(base, sid, event['lastAssistantMessage'])


if __name__ == '__main__':
    try:
        main()
    except Exception:
        pass  # advisory observer only
