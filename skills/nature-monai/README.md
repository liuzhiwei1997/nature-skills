# nature-monai

`nature-monai` helps an AI agent build, review, and debug reproducible medical-imaging
workflows with [MONAI](https://monai.io/) and PyTorch.

## Capabilities

- Designs metadata-safe NIfTI/DICOM preprocessing and dictionary transform pipelines.
- Selects datasets, deterministic caching, patch sampling, and augmentation strategies.
- Aligns network outputs, labels, losses, activations, and metrics for binary,
  multiclass, or multilabel tasks.
- Builds case-level training, validation, sliding-window inference, inversion, and save
  checks.
- Diagnoses shape, affine, interpolation, cache, determinism, metric, and memory errors.
- Guides MONAI Bundle and Auto3DSeg use without overstating clinical readiness.

## Example prompts

```text
Build a MONAI 3D multiclass segmentation pipeline for four-channel NIfTI MRI.
```

```text
Debug this MONAI transform error and give me the smallest verified patch.
```

```text
Review my sliding-window inference code for affine and orientation mistakes.
```

The skill returns explicit assumptions, runnable code or a minimal patch, verification
steps, and unresolved scientific or engineering risks.

## Contents

```text
skills/nature-monai/
├── SKILL.md
├── README.md
├── agents/openai.yaml
└── references/
    ├── workflow.md
    └── debugging.md
```
