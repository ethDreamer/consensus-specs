FAST-PATH-ONLY REVIEW — synthetic comparison, not a runnable spec patch

Start with the validator lifecycle / cap machinery:

  git diff review/pq-fast-only-base review/pq-fast-only -- fast-path-review/units/01-validator-lifecycle

All fast-side differences, suppressing common code:

  git diff review/pq-fast-only-base review/pq-fast-only

Browse the one comparison commit in a Git GUI:

  git show review/pq-fast-only

The local fast-path-review/validator-lifecycle.patch and fast-path-only.patch
contain the same views without switching branches. Current checkout and index
were left alone. No remote push was performed.

PINNED INPUTS
Full PQ-Gasper: ethereum/consensus-specs branch pq
  780d3d1f6f2d70e54adf277ae124a53b95011bc2
Fast path: ethlabs-org/consensus-specs branch pq-fast/gloas-min
  01c5c89433cd1c4602b5d08104ece6adb996987a
Common Git ancestor: 02c6914d339734be9aacc6c1cb627970b27c4cd4

Original tips are also local refs review/pq-full-source and
review/pq-fast-source. A direct comparison is available if wanted:

  git diff review/pq-full-source review/pq-fast-source -- specs/_features/pq

WHY THIS IS A SYNTHETIC VIEW
The fast branch was rebuilt from Heze/master, not from the current full PQ
branch. Directly comparing all files also reverses unrelated DC/EIP-8453 work.
This view resolves the latest named Python function/class/assignment through
each spec's phase0 -> ... -> Heze -> PQ Markdown lineage and applies the PQ
builder's deprecation lists. Thus an inherited Gloas implementation is shown
as such, rather than wrongly described as absent from the fast spec.

Identical Python ASTs (ignoring comments, docstrings and formatting) are omitted:
46 units suppressed. The remaining 97 fast-side units are
split into 22 lifecycle units, attestations/networking, keys/deposits/builders,
and other integration. Source spelling and comments are preserved in the diff.
Source-map.json records the original branch, path and line of each side.

The 49 full-PQ-only units absent from fast are listed separately in INVENTORY.txt
and source-map.json. They are not dumped into this view as pages of removals.
These include STARK aggregation/merge and aggregation-committee machinery.
Normalized YAML supplements include changed or fast-only scalar parameters;
shared values and full-only keys are omitted and recorded in the source map.
The PQ builder itself is included as an exact source diff.

LIMITS / HOW TO READ IT
This is a code review aid, not a mechanically applicable patch to convert full
PQ into fast PQ, nor proof of semantic equivalence. Structural equality does
not imply unchanged behavior when a called helper or parameter changes.
Semantically equivalent code written differently may still appear. Prose-only
requirements, Markdown table constants, tests and generated-spec substitutions
are not exhaustively compared by this extraction. Consult full-direct-spec.diff
and the pinned source for protocol-complete review. Raw spec diff is supplemental
and deliberately retains shared prose/reorganization noise.

The core spec files in BOTH synthetic commits are the unchanged fast source
tree. Only fast-path-review/ differs between base and tip. The files under
fast-path-review/units are standalone source excerpts, not importable modules.
Do not merge/cherry-pick these review commits as a protocol implementation.

One genuine tip mismatch: full PQ currently sets PTC_SIZE_PQ=32, whereas this
fast tip sets it to128. That difference is retained; it is not silently aligned
to the32-member PTC used in the earlier bandwidth projection scenario.

REPRODUCIBILITY
Build script: /Users/mark/Documents/Codex/2026-12-07/loo/outputs/fast_path_only_diff/build_review.py
Publish script: /Users/mark/Documents/Codex/2026-12-07/loo/outputs/fast_path_only_diff/publish_review.py
Manifest: /Users/mark/Documents/Codex/2026-12-07/loo/outputs/fast_path_only_diff/manifest.json
Artifacts are read from pinned Git objects, not the user's working tree.
