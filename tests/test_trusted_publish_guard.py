from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_publish_guard_trusted import FROZEN_PATHS, check_candidate


class TrustedPublishGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name) / "base"
        self.candidate = Path(self.temp.name) / "candidate"
        for checkout in (self.base, self.candidate):
            checkout.mkdir()
            for relative in FROZEN_PATHS:
                destination = checkout / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, destination)
            for family in ("receipts/immutable", "canon/nodes", "canon/source_units"):
                shutil.copytree(ROOT / family, checkout / family)

    def test_identical_reviewed_tree_passes(self):
        self.assertEqual(check_candidate(self.base, self.candidate), [])

    def test_prior_immutable_receipt_rewrite_is_rejected_even_with_candidate_ci_change(self):
        receipt = self.candidate / "receipts/immutable/example-subject/admissibility-decision-0001.yaml"
        receipt.write_text(receipt.read_text().replace(
            "Admissibility decision for upgrade claim", "Schema-valid rewritten prior decision"))
        workflow = self.candidate / ".github/workflows/validate-prime-canon.yml"
        workflow.write_text("name: candidate-owned fake validation\n")
        issues = check_candidate(self.base, self.candidate)
        self.assertTrue(any("prior reviewed object changed" in item and "admissibility-decision-0001" in item
                            for item in issues))
        self.assertTrue(any("validate-prime-canon.yml" in item for item in issues))

    def test_prior_immutable_receipt_symlink_is_rejected(self):
        receipt = self.candidate / "receipts/immutable/example-subject/admissibility-decision-0001.yaml"
        receipt.unlink()
        receipt.symlink_to(self.base / "receipts/immutable/example-subject/admissibility-decision-0001.yaml")
        self.assertTrue(any("prior reviewed object unsafe" in item and "admissibility-decision-0001" in item
                            for item in check_candidate(self.base, self.candidate)))

    def test_candidate_cannot_edit_base_owned_checker_or_codeowners(self):
        for relative in ("scripts/check_publish_guard_trusted.py", ".github/CODEOWNERS"):
            with self.subTest(relative=relative):
                path = self.candidate / relative
                original = path.read_bytes()
                path.write_bytes(original + b"\n# candidate edit\n")
                self.assertTrue(any(relative in item and "differs" in item
                                    for item in check_candidate(self.base, self.candidate)))
                path.write_bytes(original)

    def test_candidate_cannot_add_same_name_trusted_job_in_new_workflow(self):
        spoof = self.candidate / ".github/workflows/spoof.yml"
        spoof.write_text("name: spoof\non: pull_request\njobs:\n  publish-guard-trusted:\n    runs-on: ubuntu-latest\n    steps: []\n")
        self.assertTrue(any("spoof.yml" in issue and "new workflow entry" in issue
                            for issue in check_candidate(self.base, self.candidate)))

    def test_candidate_cannot_add_workflow_link(self):
        spoof = self.candidate / ".github/workflows/spoof.yml"
        spoof.symlink_to(self.base / ".github/workflows/publish-guard-trusted.yml")
        self.assertTrue(any("unsafe workflow link" in issue
                            for issue in check_candidate(self.base, self.candidate)))

    def test_candidate_dependency_shadow_is_rejected(self):
        (self.candidate / "scripts/yaml.py").write_text("raise RuntimeError('shadow')\n")
        self.assertTrue(any("yaml.py" in item and "shadows" in item
                            for item in check_candidate(self.base, self.candidate)))

    def test_new_unguarded_publish_script_is_rejected(self):
        (self.candidate / "scripts/extra.sh").write_text("cp views/rendered/item.md /tmp/out\n")
        self.assertTrue(any("unguarded publication" in item
                            for item in check_candidate(self.base, self.candidate)))


if __name__ == "__main__":
    unittest.main()
