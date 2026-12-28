import tempfile
import unittest
from pathlib import Path

from agent.cli import CORPUS, demo_script
from agent.executor import Executor
from agent.model import Action, ScriptedModel
from agent.state import RunState
from agent.tools import default_registry


class ExecutorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.checkpoint = Path(self.tmp.name) / "state.json"
        self.notes = {}

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, script, max_steps=25):
        return Executor(ScriptedModel(script), default_registry(CORPUS, self.notes),
                        self.checkpoint, max_steps=max_steps)

    def test_risky_tool_pauses_at_approval_gate(self):
        state = self.make(demo_script()).start("research")
        self.assertEqual(state.status, "waiting_approval")
        self.assertEqual(state.pending_action["tool"], "publish")
        self.assertEqual([s.tool for s in state.steps], ["search", "write_note"])

    def test_resume_with_approval_completes_run(self):
        self.make(demo_script()).start("research")
        state = self.make(demo_script()).resume(approve_pending=True)
        self.assertEqual(state.status, "done")
        self.assertEqual(state.steps[-1].tool, "publish")
        self.assertIn("published", state.steps[-1].observation)

    def test_resume_without_approval_stays_paused(self):
        self.make(demo_script()).start("research")
        state = self.make(demo_script()).resume()
        self.assertEqual(state.status, "waiting_approval")

    def test_checkpoint_round_trips_from_disk(self):
        self.make(demo_script()).start("research")
        loaded = RunState.load(self.checkpoint)
        self.assertEqual(loaded.goal, "research")
        self.assertEqual(loaded.notes, {})  # notes live in the tool closure; steps carry the record
        self.assertEqual(len(loaded.steps), 2)

    def test_step_budget_stops_runaway_loop(self):
        script = [Action("tool", "search", {"query": "vector"}, "again")] * 50
        state = self.make(script, max_steps=5).start("loop")
        self.assertEqual(state.status, "budget_exhausted")
        self.assertEqual(len(state.steps), 5)

    def test_tool_failure_becomes_observation(self):
        script = [Action("tool", "search", {}, "missing arg")]
        state = self.make(script).start("fail")
        self.assertEqual(state.steps[0].status, "failed")
        self.assertIn("error", state.steps[0].observation)


if __name__ == "__main__":
    unittest.main()
