---
name: nature-monai
description: >-
  Design, implement, review, and debug reproducible medical-imaging deep-learning
  workflows with MONAI and PyTorch. Use for MONAI transforms, datasets and caching,
  NIfTI/DICOM loading, segmentation or classification training, sliding-window
  inference, metrics, checkpointing, Auto3DSeg, MONAI Bundles, and deployment-ready
  medical AI pipelines. Return runnable code plus explicit shape, metadata,
  reproducibility, and validation checks.
---

# Nature MONAI

Build a scientifically defensible MONAI workflow rather than a generic PyTorch demo.
Prefer the smallest runnable solution that preserves spatial metadata and makes every
data assumption explicit.

## Start with an intake contract

Before writing code, identify or state assumptions for:

- task and label semantics;
- file format, image keys, modalities, and channel order;
- spatial dimensionality, orientation, spacing, and expected tensor shape;
- train/validation/test split unit, especially patient or study identity;
- target hardware, memory budget, and installed MONAI/PyTorch versions;
- required output: training script, inference script, Bundle, review, or diagnosis.

Ask only for missing information that changes correctness. If proceeding without an
answer, label assumptions next to the relevant code.

## Route the request

- For a new or repaired training/inference pipeline, read
  [references/workflow.md](references/workflow.md).
- For shape, metadata, transform, caching, or inference failures, read
  [references/debugging.md](references/debugging.md).
- For a version-sensitive API, verify the installed signature first with Python
  introspection and then consult the matching official MONAI documentation. Never
  invent a parameter from memory.

## Build in this order

1. **Inspect data.** Load one image and label before composing transforms. Report
   keys, shape, dtype, affine, spacing, orientation, intensity range, and label values.
2. **Define preprocessing.** Use dictionary transforms for keyed samples. Put
   deterministic transforms before random transforms. Preserve `MetaTensor` metadata.
3. **Split safely.** Split by patient or study before patch extraction or augmentation.
   Do not let related scans cross partitions.
4. **Choose sampling and caching.** Match foreground-aware sampling to the task. Cache
   only deterministic work and explain memory/latency trade-offs.
5. **Construct the network and loss.** Derive `in_channels`, `out_channels`, activation,
   target encoding, and loss from the declared data contract.
6. **Train reproducibly.** Seed MONAI and data-loader workers, record versions and
   configuration, validate on full cases, and checkpoint by a named validation metric.
7. **Infer in physical space.** Use sliding-window inference when volumes exceed memory;
   invert spatial transforms before saving predictions where required.
8. **Validate outputs.** Check shapes, finite values, class ranges, affine alignment,
   leakage, metric semantics, and a saved prediction reopened from disk.

## Non-negotiable guardrails

- Never silently discard affine, spacing, orientation, or original-shape metadata.
- Never resize labels with linear or higher-order interpolation; use nearest-neighbour
  interpolation for discrete masks.
- Never apply random augmentation to validation or test data.
- Never report patch-level validation as though it were case-level performance.
- Never add `EnsureChannelFirstd` without establishing the source channel convention.
- Never hard-code `out_channels`, softmax/sigmoid, or one-hot behaviour independently;
  specify their joint binary or multiclass contract.
- Never claim clinical readiness from technical validation alone. Separate engineering
  checks from external, subgroup, calibration, and prospective clinical validation.
- Do not hide uncertainty with broad exception handling or fabricate data-dependent
  metrics, class weights, spacings, or regions of interest.

## Output contract

Return, in this order:

1. **Assumptions** — concise, testable statements.
2. **Implementation** — runnable code with imports, configuration, and paths exposed.
3. **Verification** — exact smoke-test commands or assertions and expected invariants.
4. **Risks** — unresolved data, version, leakage, or clinical-generalisation concerns.

For reviews and debugging, replace the implementation with a minimal patch and explain
the root cause. Distinguish facts observed from supplied artifacts, MONAI API facts,
and recommendations.
