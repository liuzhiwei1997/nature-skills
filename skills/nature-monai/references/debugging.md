# MONAI debugging playbook

Reduce every failure to one sample, one transform graph, one batch, and one forward pass.
Do not start by changing several transforms or training parameters at once.

## Capture the environment

Run and retain:

```bash
python -c "import monai; monai.config.print_config()"
python -c "import torch; print(torch.__version__, torch.cuda.is_available())"
```

Print the signature of a disputed API in the same environment:

```python
import inspect
from monai.inferers import sliding_window_inference
print(inspect.signature(sliding_window_inference))
```

## Localise a transform failure

Apply transforms one at a time and print, for every key:

- Python type, tensor shape, and dtype;
- metadata keys, affine, spatial shape, and filename;
- finite-value status, intensity range, and unique label values;
- transform name and whether it is random or invertible.

Temporarily use `num_workers=0` so the original traceback is visible. Re-enable workers
only after the single-process path succeeds.

Common diagnoses:

| Symptom | Check first |
|---|---|
| channel assertion or unexpected rank | source array layout and channel metadata |
| image/label mismatch | paired spatial keys, affines, interpolation modes, crop history |
| label values become fractional | non-nearest interpolation applied to a mask |
| stale result after transform change | persistent/cache dataset invalidation |
| random validation scores | randomness in validation graph, seed/worker setup, train mode |
| CUDA out of memory | input/ROI shape, dtype, activations, SW batch size, retained graph |
| prediction shifted on save | missing inversion or wrong affine/orientation |
| Dice unexpectedly high | background inclusion, leakage, empty classes, patch aggregation |

## Shape ledger

Write a shape ledger instead of guessing. A 3D segmentation example should account for:

```text
file array -> transformed sample [C,H,W,D]
batch       -> network input [B,C,H,W,D]
logits      -> [B,K,H,W,D]
target      -> class-index [B,1,H,W,D] or one-hot [B,K,H,W,D]
prediction  -> declared binary/multiclass/multilabel representation
saved mask  -> spatial array plus source-aligned affine
```

If dimensions differ, identify exactly which transform or collation step introduced the
difference. Do not repair an unexplained mismatch with `squeeze`, `unsqueeze`, or reshape.

## Numerical and metric failures

Assert finite inputs, logits, loss, and gradients. Inspect intensity normalisation and
empty foreground crops before lowering the learning rate. For metrics, construct a tiny
synthetic prediction with a known result and verify activation, discretisation, one-hot
conversion, background policy, reduction, and empty-class handling independently.

## Minimal evidence to return

Provide the first failing stage, observed and expected shapes/metadata, root cause, the
smallest corrective patch, and a regression assertion. If the evidence is insufficient,
request the transform representation, one de-identified sample summary, complete traceback,
and `monai.config.print_config()` output rather than speculating.
