# Protected-base publication and immutable-history guard

The required `validate` and `publish-guard-check` jobs run candidate-owned
code. A branch can rewrite a committed immutable receipt while those jobs pass
schema and usage checks. The protected-base `publish-guard-trusted` workflow
checks the exact PR head using only the protected base's checker. It rejects
changes to previously committed immutable receipts, nodes and source units;
rejects unsafe links and special files; freezes the complete workflow tree,
CODEOWNERS, validation and publication enforcement files; and runs the
base-owned usage scanner without executing candidate code.

The source activation is ordered:

1. Independently review the exact additive guard PR and merge it under the
   existing required checks and last-push review. Confirm signed protected
   main and the reviewed tree.
2. Open an inert candidate against the new protected base. Verify a genuine
   successful `pull_request_target` run of
   `.github/workflows/publish-guard-trusted.yml` on its exact base/head. Read
   the run ID, event, workflow path, GitHub Actions app, and job log's checked
   base/head. A context name and app ID alone do not prove workflow identity.
3. Snapshot the active ruleset, then add app-bound `publish-guard-trusted` to
   its required checks and require code-owner review, retaining every existing
   required context, strict checks, last-push review, active enforcement and
   no bypass. Each write needs a durable START, exact payload, rollback payload,
   authoritative readback, and reconciliation before any uncertain retry.
4. Confirm the canary's required checks and ruleset readback, then close the
   inert canary unmerged. Future changes to frozen enforcement files need a
   separately reviewed policy successor and ordered ruleset transition.

This guard does not install a human signer, approve promotion, publish a
rendered subject, launch a paid Daybreak scan, or close a finding.
