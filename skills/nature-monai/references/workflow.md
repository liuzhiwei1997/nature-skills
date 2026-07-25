# MONAI workflow patterns

Use this reference when constructing a training or inference pipeline. Confirm API
signatures against the installed MONAI version because names and defaults evolve.

## Data and transform boundary

Prefer a list of dictionaries with stable keys such as `image`, `label`, and `case_id`.
Create separate transform graphs:

1. common deterministic loading and spatial normalisation;
2. training-only crop and random augmentation;
3. validation preprocessing without randomness;
4. post-processing and inversion for saved predictions.

Typical deterministic transforms include loading, channel normalisation, orientation,
spacing, intensity scaling, and foreground cropping. Typical random transforms include
patch sampling, flips, rotations, intensity shifts, and noise. Check the transform
trace and metadata after a single sample before enabling multiprocessing or caching.

For paired image/label spatial transforms, pass both keys together and use interpolation
modes appropriate to each key. A discrete label requires nearest-neighbour interpolation.

## Dataset choice

- Use `Dataset` for correctness-first baselines and cheap pipelines.
- Use `CacheDataset` when deterministic preprocessing is repeatedly expensive and the
  cached prefix fits memory.
- Use `PersistentDataset` when preprocessing is expensive, RAM is constrained, and a
  reusable disk cache is acceptable.
- Consider smart or runtime caching only after measuring the baseline.

Place random transforms after the cached deterministic prefix. Treat cache directories
as derived artifacts: version them by transform/configuration identity, not as source data.

## Model contract

Write down these coupled choices before creating the network:

| Task | Output | Target | Typical probability rule |
|---|---|---|---|
| Binary segmentation | one logit channel | binary mask | sigmoid + threshold |
| Multiclass segmentation | one channel per exclusive class | class index or one-hot, matching loss | softmax + argmax |
| Multilabel segmentation | one channel per non-exclusive label | multi-hot channels | per-channel sigmoid |

Configure loss and metrics consistently with background inclusion and target encoding.
Verify one forward pass before training: input and output shapes, finite loss, successful
backpropagation, and nonzero gradient norm.

## Training and validation

- Call MONAI determinism utilities before creating random transforms and loaders.
- Seed loader workers with MONAI's worker initialisation pattern and generator where
  exact replay is required.
- Record package versions, seed, split manifest, transform configuration, voxel spacing,
  patch size, batch size, optimiser, scheduler, and checkpoint-selection rule.
- Aggregate validation per full case. For segmentation, state whether Dice includes
  background and how empty ground-truth classes are handled.
- Save model state, optimiser/scheduler state, epoch, best metric, configuration, and
  enough label semantics to reconstruct inference.

Determinism may reduce performance and can still depend on hardware and library kernels;
describe the achieved reproducibility boundary rather than promising bitwise identity.

## Sliding-window inference

Choose ROI size in the same axis order as the model input. Ensure it is compatible with
the network's downsampling constraints. Set overlap deliberately and select constant or
Gaussian blending based on seam behaviour. Tune sliding-window batch size independently
of training batch size.

Post-process logits according to the model contract, invert preprocessing transforms
when outputs must align with the source image, save with the correct affine, reopen the
saved file, and verify shape and physical alignment.

## Bundles and Auto3DSeg

Use a MONAI Bundle when configuration-driven reproducibility, model packaging, or MONAI
Bundle tooling is part of the requested deliverable. Keep environment, network,
preprocessing, inference, and metadata contracts explicit; validate the Bundle with the
matching MONAI tooling.

Use Auto3DSeg when the user explicitly wants automated 3D segmentation experimentation
and can provide a valid dataset description. Do not present it as a substitute for data
quality review, leakage-safe splitting, or external validation.

## Primary documentation

- MONAI documentation: <https://docs.monai.io/>
- MONAI source and release notes: <https://github.com/Project-MONAI/MONAI>
- MONAI tutorials: <https://github.com/Project-MONAI/tutorials>
- MONAI Bundle specification: <https://docs.monai.io/en/stable/bundle.html>
- Auto3DSeg documentation: <https://docs.monai.io/en/stable/auto3dseg.html>
