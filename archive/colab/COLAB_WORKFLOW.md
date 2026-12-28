# CURIOX 3D Animation Studio — Google Colab GPU Workflow (V1)

> **Status note**: These scripts passed local CPU-only syntax, dry-run, and sync tests. **GPU Cycles rendering (`OPTIX`/`CUDA`) is UNVERIFIED until you execute the 1-frame smoke test on a real Google Colab T4 runtime.**

## Overview

This integration connects **GitHub** (code & docs), **Google Drive** (large GLB assets, `.blend` scenes, checkpoints, rendered frames, MP4 outputs), and **Google Colab** (free NVIDIA T4 GPU when available, with automatic `OPTIX → CUDA → CPU` fallback).

No existing `scenes/`, `curiox/`, or `assets/v2/` files are modified or overwritten.

## Google Drive Folder Layout

Create this folder in your Google Drive (`My Drive`):

```text
CURIOX_Studio/
├── assets/
│   └── v2/
│       ├── optimized/      # raju_indian_opt.glb, parrot_tota_rigged_v1_1.glb
│       ├── textures/       # Poly Haven 1K PBR textures
│       └── props/          # Clay pot, diya, bench, shrub, grass GLTFs
├── scenes_blend/           # Packed .blend files ready for headless Cycles
└── build/
    └── colab_renders/      # Output frames + checkpoint.json
```

> Never commit large `.glb`, `.blend`, `.wav`, or `.mp4` binaries to GitHub. Transfer them through `CURIOX_Studio/` on Google Drive.

## Quick Start in Google Colab

1. Open [Google Colab](https://colab.research.google.com/) and upload `colab/curiox_gpu_runner.ipynb`.
2. Choose **Runtime → Change runtime type → T4 GPU** (free tier, subject to availability).
3. Run cells top-to-bottom:
   - **Step 1**: Mount Google Drive and inspect GPU with `nvidia-smi`.
   - **Step 2**: Clone (or safely fast-forward pull) `CURIOX-3D-Animation-Studio`.
   - **Step 3**: Install headless Blender `4.0.2` and `ffmpeg` (skip if already installed).
   - **Step 4**: Pull missing assets from Drive with `colab/drive_sync.py pull`.
   - **Step 5**: Run GPU detection (`--detect-only`).
   - **Step 6**: Run a **1-frame smoke test** via `colab/gpu_detect_and_render.py` (`OPTIX → CUDA → CPU`).
   - **Step 7**: Render full frame range with automatic checkpoint/resume.
   - **Step 8**: Push rendered frames and `checkpoint.json` back to Drive with `colab/drive_sync.py push`.

## CLI Reference

### 1. Detect GPU & Fallback Chain

```bash
python3 colab/gpu_detect_and_render.py --detect-only
```

### 2. Dry-Run Render Plan (Safe Locally on CPU)

```bash
python3 colab/gpu_detect_and_render.py \
  --blend path/to/scene.blend \
  --output-dir build/colab_renders \
  --start 1 --end 24 \
  --dry-run
```

### 3. Headless Render with Resume & Auto-Fallback

```bash
python3 colab/gpu_detect_and_render.py \
  --blend /content/drive/MyDrive/CURIOX_Studio/scenes_blend/test_scene.blend \
  --output-dir build/colab_renders \
  --start 1 --end 24 \
  --samples 32 \
  --format PNG
```

- Order tried: `OPTIX` → `CUDA` → `CPU` (falls back automatically if a backend fails).
- Use `--cpu-only` to force CPU Cycles rendering.
- Completed frames are saved atomically in `checkpoint.json` and already-existing non-empty frame files are skipped on resume (never overwritten).

### 4. Non-Destructive Google Drive Sync

```bash
# Inspect local vs Drive status
python3 colab/drive_sync.py status --drive-root /content/drive/MyDrive/CURIOX_Studio

# Pull missing assets from Drive -> Colab workspace
python3 colab/drive_sync.py pull --drive-root /content/drive/MyDrive/CURIOX_Studio --verify-hash

# Push missing renders/checkpoints from Colab workspace -> Drive
python3 colab/drive_sync.py push --drive-root /content/drive/MyDrive/CURIOX_Studio --subpaths build/colab_renders
```

- `drive_sync.py` **never overwrites or deletes** existing files at the destination. Size or SHA-256 mismatches are reported in `conflicts` and existing destination files are preserved.

## Free-Tier Colab Limits & Best Practices

- **GPU availability**: Free T4 (~15 GB VRAM) is subject to unpublished quotas and availability; L4/A100/H100/G4 require paid Compute Units.
- **Session limits**: Maximum 12 hours per free run; idle notebooks disconnect automatically; closing the tab terminates the VM and wipes `/content/`.
- **Checkpointing**: Always run `drive_sync.py push` periodically (or point `--output-dir` directly inside Google Drive for small batches) so disconnects never lose rendered frames.
- **1-Frame T4 Verification Checklist**:
  1. Confirm `nvidia-smi` reports `Tesla T4` (or another NVIDIA GPU).
  2. Confirm Blender logs `OK via OPTIX` or `OK via CUDA` (not silent CPU fallback).
  3. Inspect the rendered PNG frame visually and record seconds/frame before running longer sequences.
  4. Verify `checkpoint.json` records the frame and re-running skips it cleanly.
