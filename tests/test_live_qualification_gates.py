"""Pure, hardware-free regression tests for live qualification acceptance gates."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.check_live_qualification import inspect_report
from tools import platform_qualification


SHA = "a" * 40
ACTOR = "test-operator"
ARN = "arn:aws:sts::123456789012:assumed-role/saga-live-qualification/test-session"


def report(*rows: tuple[str, str], evidence: dict | None = None) -> dict:
    gates = [{"id": gate_id, "status": status} for gate_id, status in rows]
    if evidence:
        gates[-1]["evidence"] = evidence
    return {"schema": 1, "generated_at_utc": "2026-11-20T00:00:00+00:00", "gates": gates,
            "source_commit": SHA, "workflow_run_id": "123456"}


def environment(**kwargs: str) -> dict[str, str]:
    base = {
        "GITHUB_SHA": SHA, "GITHUB_ACTOR": ACTOR,
        "GITHUB_RUN_ID": "123456",
        "SAGA_PHYSICAL_OPERATOR_CONFIRMED": "true",
        "SAGA_PHYSICAL_GPU_DRIVER": "Test GPU, driver 123",
        "SAGA_PHYSICAL_GAMEPAD_ID": "Test USB controller",
    }
    base.update(kwargs)
    return base


class LiveQualificationEvidenceTest(unittest.TestCase):
    def physical(self, gpu="PASS_PHYSICAL", gamepad="PASS_PHYSICAL", gpio="READY_UNEXECUTED"):
        return report(
            ("vulkan-swapchain-present", gpu),
            ("physical-gamepad", gamepad),
            ("machine-control-software", "PASS"),
            ("physical-gpio", gpio),
            ("physical-machine-control", "READY_UNEXECUTED"),
        )

    def test_physical_core_pass_is_not_an_actuator_attestation(self):
        record = inspect_report(self.physical(), "physical", environment())
        self.assertEqual(record["status"], "PASS")
        self.assertEqual(record["optional_unverified_gates"]["physical-machine-control"], "READY_UNEXECUTED")
        self.assertFalse(record["problems"])
        self.assertIn("not an independent", record["operator_declaration"]["disclaimer"])

    def test_vulkan_device_type_is_required_for_physical_evidence(self):
        classify = platform_qualification.classify_vulkan_device
        prefix = "Vulkan device=Test api=1.3.0 swapchain=128x96 images=2 format=1"
        for kind, expected in ((1, "PASS_PHYSICAL"), (2, "PASS_PHYSICAL"),
                               (3, "PASS_NON_PHYSICAL_DEVICE"), (4, "PASS_SOFTWARE_DEVICE"),
                               (0, "PASS_NON_PHYSICAL_DEVICE")):
            info = f"{prefix} device_type={kind} vendor_id=123 device_id=456 driver_version=1"
            self.assertEqual(classify(info, "system")[0], expected)
        self.assertEqual(classify(prefix, "system")[0], "FAIL")

    def test_software_gpu_is_not_physical_success(self):
        record = inspect_report(self.physical(gpu="PASS_SOFTWARE_DEVICE"), "physical", environment())
        self.assertEqual(record["status"], "INCOMPLETE")
        self.assertTrue(any("vulkan-swapchain-present" in x for x in record["problems"]))

    def test_missing_gamepad_and_operator_confirmation_fail_closed(self):
        record = inspect_report(
            self.physical(gamepad="BLOCKED"), "physical",
            environment(SAGA_PHYSICAL_OPERATOR_CONFIRMED="false", SAGA_PHYSICAL_GAMEPAD_ID=""),
        )
        self.assertEqual(record["status"], "INCOMPLETE")
        self.assertTrue(any("gamepad" in x for x in record["problems"]))
        self.assertTrue(any("operator confirmation" in x for x in record["problems"]))

    def test_requested_gpio_verification_must_pass(self):
        env = environment(SAGA_GPIO_LIVE="1")
        self.assertEqual(inspect_report(self.physical(), "physical", env)["status"], "INCOMPLETE")
        self.assertEqual(inspect_report(self.physical(gpio="PASS_OPERATOR_PIN"), "physical", env)["status"], "PASS")

    def test_aws_skipped_gate_never_passes(self):
        record = inspect_report(report(("aws-live-account", "READY_UNEXECUTED")), "aws", environment())
        self.assertEqual(record["status"], "INCOMPLETE")
        self.assertIn("missing redacted STS principal identity evidence", record["problems"])

    def test_aws_requires_redacted_identity(self):
        hash_value = hashlib.sha256(ARN.encode()).hexdigest()
        record = inspect_report(
            report(("aws-live-account", "PASS"), evidence={"principal_sha256": hash_value, "approved_role_verified": True}),
            "aws", environment(),
        )
        self.assertEqual(record["status"], "PASS")
        self.assertEqual(record["cloud_evidence"]["principal_sha256"], hash_value)
        self.assertNotIn("123456789012", json.dumps(record))

    def test_aws_unverified_role_is_incomplete(self):
        digest = hashlib.sha256(ARN.encode()).hexdigest()
        data = report(("aws-live-account", "PASS"), evidence={"principal_sha256": digest})
        receipt = inspect_report(data, "aws", environment())
        self.assertEqual(receipt["status"], "INCOMPLETE")
        self.assertTrue(any("approved OIDC role" in x for x in receipt["problems"]))

    def test_cloud_rejects_different_assumed_role(self):
        def fake_run_source(_source, *, output, **_kwargs):
            output(ARN)

        with patch.object(platform_qualification, "_module_available", return_value=True), \
             patch("saga.api.run_source", side_effect=fake_run_source), \
             patch.dict("os.environ", {
                 "SAGA_AWS_LIVE": "1",
                 "SAGA_AWS_EXPECTED_ROLE_ARN": "arn:aws:iam::123456789012:role/unapproved-role",
             }):
            data = platform_qualification.qualify_aws()
        self.assertEqual(data["status"], "FAIL")
        self.assertNotIn("123456789012", json.dumps(data))

    def test_stale_report_from_other_commit_or_run_is_rejected(self):
        data = self.physical()
        data["source_commit"] = "b" * 40
        data["workflow_run_id"] = "999999"
        record = inspect_report(data, "physical", environment())
        self.assertEqual(record["status"], "INCOMPLETE")
        self.assertTrue(any("source commit" in x for x in record["problems"]))
        self.assertTrue(any("workflow run" in x for x in record["problems"]))

    def test_missing_sha_or_duplicate_gates_fail(self):
        data = self.physical()
        data["gates"].append({"id": "physical-gamepad", "status": "PASS_PHYSICAL"})
        record = inspect_report(data, "physical", environment(GITHUB_SHA="not-a-sha"))
        self.assertEqual(record["status"], "INCOMPLETE")
        self.assertTrue(any("duplicate gate" in x for x in record["problems"]))
        self.assertTrue(any("GITHUB_SHA" in x for x in record["problems"]))

    def test_cloud_runtime_evidence_redacts_account_number(self):
        def fake_run_source(_source, *, output, **_kwargs):
            output(ARN)

        with patch.object(platform_qualification, "_module_available", return_value=True), \
             patch("saga.api.run_source", side_effect=fake_run_source), \
             patch.dict("os.environ", {
                 "SAGA_AWS_LIVE": "1",
                 "SAGA_AWS_EXPECTED_ROLE_ARN": "arn:aws:iam::123456789012:role/saga-live-qualification",
             }):
            data = platform_qualification.qualify_aws()
        self.assertEqual(data["status"], "PASS", data)
        self.assertEqual(data["evidence"]["principal_sha256"], hashlib.sha256(ARN.encode()).hexdigest())
        self.assertIs(data["evidence"]["approved_role_verified"], True)
        self.assertNotIn("123456789012", json.dumps(data))
        self.assertNotIn(ARN, json.dumps(data))


if __name__ == "__main__":
    unittest.main()
