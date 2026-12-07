import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

PLUGIN = Path(__file__).resolve().parents[1] / 'run-receipts'


class TestGrokReceipts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.root = self.home / 'detached plugin'
        self.data = self.home / 'plugin data'
        shutil.copytree(PLUGIN, self.root)
        self.data.mkdir()

    def event(self, event, raw=None, **args):
        import re
        wire = re.sub(r'(?<!^)(?=[A-Z])', '_', event).lower()
        manifest = json.loads((self.root / '.grok-plugin/plugin.json').read_text())
        hooks = self.root / manifest['hooks']
        [group] = json.loads(hooks.read_text())['hooks'][event]
        [hook] = group['hooks']
        self.assertFalse(hook.get('failClosed'))
        env = dict(PATH=os.defpath, HOME=str(self.home), GROK_PLUGIN_ROOT=str(self.root),
                   GROK_PLUGIN_DATA=str(self.data), GROK_HOOK_EVENT=wire)
        payload = dict(hookEventName=wire, hook_event_name=event, sessionId='synthetic', **args)
        p = subprocess.run([hooks.parent / hook['command']], cwd=self.home, text=True,
                           capture_output=True, timeout=3, env=env,
                           input=json.dumps(payload) if raw is None else raw)
        self.assertEqual((p.returncode, p.stdout, p.stderr), (0, '', ''))

    def receipt(self):
        raw = (self.data / 'run-receipts/receipts.jsonl').read_text()
        self.assertNotIn('SYNTHETIC_PRIVATE', raw)
        return json.loads(raw)

    def test_metadata_only_stop_observation_and_subagent_filter(self):
        self.event('SessionStart', source='startup')
        self.event('PostToolUse', toolName='read_file', toolInput={'x': 'SYNTHETIC_PRIVATE'})
        self.event('PostToolUseFailure', toolName='bash', error='SYNTHETIC_PRIVATE')
        self.event('PostToolUse', toolName='grep', subagentType='tester')
        self.event('Stop', reason='end_turn', lastAssistantMessage='SYNTHETIC_PRIVATE')
        self.event('SessionEnd', reason='other')
        row = self.receipt()
        self.assertEqual((row['tool_calls'], row['tool_errors'], row['outcome']), (2, 1, 'observed_stop'))

    def test_observed_stop_without_tools_is_not_completion(self):
        self.event('SessionStart')
        self.event('Stop', reason='end_turn', lastAssistantMessage='SYNTHETIC_PRIVATE')
        self.event('SessionEnd', reason='prompt_input_exit')
        self.assertEqual(self.receipt()['outcome'], 'observed_stop')

    def test_empty_stop_is_a_suspicious_failure(self):
        self.event('SessionStart')
        self.event('Stop', reason='end_turn', lastAssistantMessage='')
        self.event('SessionEnd', reason='other')
        row = self.receipt()
        self.assertEqual((row['outcome'], row.get('cause')), ('failed', 'empty_response'))
        query = subprocess.run(
            [sys.executable, self.root / 'scripts/receipts_query.py', 'suspicious'], cwd=self.home,
            env=dict(PATH=os.defpath, HOME=str(self.home),
                     RUN_RECEIPTS_DIR=str(self.data / 'run-receipts')),
            capture_output=True, text=True, timeout=3,
        )
        self.assertEqual((query.returncode, query.stderr), (0, ''))
        self.assertEqual(json.loads(query.stdout), {'action': 'suspicious', 'count': 1, 'receipts': [row]})

    def test_api_failure_overrides_prior_stop(self):
        self.event('SessionStart')
        self.event('Stop', reason='end_turn', lastAssistantMessage='hello')
        self.event('StopFailure', error='rate_limit', errorDetails='SYNTHETIC_PRIVATE')
        self.event('SessionEnd')
        row = self.receipt()
        self.assertEqual((row['outcome'], row['cause']), ('failed', 'rate_limit'))

    def test_absent_answer_does_not_assert_success(self):
        self.event('SessionStart')
        self.event('Stop', reason='end_turn')
        self.event('SessionEnd')
        self.assertEqual(self.receipt()['outcome'], 'no_turn')

    def test_invalid_json_is_silent(self):
        self.event('SessionStart', raw='{')
        self.assertFalse((self.data / 'run-receipts').exists())
