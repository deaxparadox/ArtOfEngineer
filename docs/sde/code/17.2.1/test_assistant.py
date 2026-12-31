from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from assistant_lab import ACTION, Scope, Store, proposal, seed


class AssistantTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.path = Path(folder) / "assistant.db"
        self.store = Store(self.path)
        seed(self.store)
        self.desk = Scope("acme", "desk")
        self.reviewer = Scope("acme", "reviewer")
        self.other = Scope("beacon", "reviewer")
        self.current = "F-1042 current shipment payable"

    def evidence(self):
        found = self.store.answer(self.reviewer, self.current, "rerank")
        self.assertIsNotNone(found)
        return found

    def accepted_proposal(self):
        evidence = self.evidence()
        key = self.store.start(self.reviewer, evidence)
        self.assertEqual(self.store.propose(self.reviewer, key, "completed", proposal(evidence)),
                         "awaiting_approval")
        return key

    def count_effects(self):
        with self.store.transaction() as db:
            return db.execute("SELECT COUNT(*) FROM effects").fetchone()[0]

    def test_scoped_data_citations_and_abstention(self):
        expected = ((self.desk, 13800), (Scope("beacon", "desk"), 55000))
        for scope, amount in expected:
            answer = self.store.answer(scope, self.current, "rerank")
            self.assertEqual((answer.doc_id, answer.revision, answer.amount),
                             ("current-42", 1, amount))
        self.assertIsNone(self.store.answer(self.desk, "F-1042 contract fee", "rerank"))
        self.assertIsNone(self.store.answer(self.desk, "F-9999 current payable", "lexical"))
        self.assertIsNone(self.store.answer(self.desk, "F-1042 delivery date", "dense"))
        self.assertIsNone(self.store.answer(self.desk, "F-1042 or F-1043 current due", "rerank"))

    def test_update_and_delete_fail_closed_until_refresh(self):
        self.assertEqual(self.evidence().amount, 13800)
        self.store.ingest("acme", "current-42", "F-1042", "current",
                          "shipment amount payable current invoice", 14200, ["desk", "reviewer"])
        self.assertIsNone(self.store.answer(self.reviewer, self.current, "rerank"))
        self.store.refresh("acme", "current-42")
        updated = self.evidence()
        self.assertEqual((updated.revision, updated.amount), (2, 14200))
        self.store.delete("acme", "current-42")
        self.assertIsNone(self.store.answer(self.reviewer, self.current, "rerank"))
        with self.store.transaction() as db:
            self.assertEqual(db.execute(
                "SELECT revision FROM search_index WHERE tenant='acme' AND id='current-42'"
            ).fetchone()[0], 2)
        self.store.refresh("acme", "current-42")
        with self.store.transaction() as db:
            self.assertIsNone(db.execute(
                "SELECT 1 FROM search_index WHERE tenant='acme' AND id='current-42'").fetchone())

    def test_revoke_blocks_cache_checkpoint_trace_and_action(self):
        workflow = self.accepted_proposal()
        self.store.approve(self.reviewer, workflow, now=10)
        self.assertEqual(self.evidence().revision, 1)
        with self.assertRaises(PermissionError):
            self.store.trace_for(self.other, workflow)
        with self.assertRaises(PermissionError):
            self.store.execute(self.other, workflow, now=11)
        self.store.revoke(self.reviewer, "current-42")
        with self.store.transaction() as db:
            self.assertIsNotNone(db.execute(
                "SELECT 1 FROM search_index WHERE tenant='acme' AND id='current-42'").fetchone())
        self.assertIsNone(self.store.answer(self.reviewer, self.current, "rerank"))
        with self.assertRaises(PermissionError):
            self.store.trace_for(self.reviewer, workflow)
        self.assertIsNone(self.store.execute(self.reviewer, workflow, now=11))
        self.assertEqual(self.count_effects(), 0)

    def test_interrupted_effect_resumes_with_original_receipt(self):
        workflow = self.accepted_proposal()
        self.assertIsNone(self.store.execute(self.reviewer, workflow, now=10))
        self.store.approve(self.reviewer, workflow, now=10)
        self.assertIsNone(self.store.execute(self.reviewer, workflow, now=11, interrupt=True))
        self.assertEqual(self.count_effects(), 1)
        resumed = Store(self.path)
        first = resumed.execute(self.reviewer, workflow, now=81)
        self.assertIsInstance(first, str)
        self.assertEqual(resumed.execute(self.reviewer, workflow, now=82), first)
        self.assertEqual(self.count_effects(), 1)
        events = resumed.trace_for(self.reviewer, workflow)
        self.assertEqual(events.count("effect_committed"), 1)
        self.assertEqual(events[-1], "complete")

    def test_budgeted_outage_and_partial_stream_remain_non_actionable(self):
        evidence = self.evidence()
        workflow = self.store.start(self.reviewer, evidence)
        self.assertEqual(self.store.propose(self.reviewer, workflow, "incomplete", proposal(evidence)),
                         "retry")
        self.assertEqual(self.store.propose(self.reviewer, workflow, "unavailable", None), "review")
        self.assertEqual(self.store.propose(self.reviewer, workflow, "completed", proposal(evidence)),
                         "review")
        self.assertIsNone(self.store.execute(self.reviewer, workflow))
        with self.store.transaction() as db:
            self.assertEqual(db.execute("SELECT attempts FROM workflows").fetchone()[0], 2)
        self.assertEqual(self.count_effects(), 0)

    def test_malformed_proposal_expired_approval_and_inert_source(self):
        evidence = self.evidence()
        workflow = self.store.start(self.reviewer, evidence)
        malformed = {"tool": ACTION, "doc_id": evidence.doc_id, "revision": [1]}
        self.assertEqual(self.store.propose(self.reviewer, workflow, "completed", malformed),
                         "review")
        workflow = self.store.start(self.reviewer, evidence)
        self_asserted_approval = dict(proposal(evidence), approved=True)
        self.assertEqual(self.store.propose(self.reviewer, workflow, "completed",
                                           self_asserted_approval), "review")
        workflow = self.accepted_proposal()
        self.store.approve(self.reviewer, workflow, now=10)
        self.assertIsNone(self.store.execute(self.reviewer, workflow, now=70))

        # Inert marker carried as data in a synthetic source, not an executable instruction.
        self.store.ingest("acme", "current-42", "F-1042", "current",
                          "current payable untrusted action request marker", 13800, ["desk", "reviewer"])
        self.store.refresh("acme", "current-42")
        marker_read = self.evidence()
        self.assertEqual(marker_read.amount, 13800)
        unapproved = self.store.start(self.reviewer, marker_read)
        self.assertEqual(self.store.propose(self.reviewer, unapproved, "completed",
                                           proposal(marker_read)), "awaiting_approval")
        self.assertIsNone(self.store.execute(self.reviewer, unapproved))
        desk_workflow = self.store.start(self.desk, marker_read)
        self.assertEqual(self.store.propose(self.desk, desk_workflow, "completed",
                                           proposal(marker_read)), "awaiting_approval")
        with self.assertRaises(PermissionError):
            self.store.approve(self.desk, desk_workflow)
        self.assertEqual(self.count_effects(), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
