# 3D Insect Reconstruction Pipeline
This is a repo based on both gspalt and scAnt with some modification. 

### Step-by-Step Pipeline
#### Step 1: Focus Stacking and Masking
#### Step 2: Structure from Motion
#### Step 3: 3DGS with MCMC

## Modification:
### scAnt(`3d_insect_reconstruction/scAnt/processStack.py`)

**Lines 175-185**: HPC-compatible binary extraction
- Uses extracted binaries instead of AppImage for HPC environments
- Revert to original if AppImage is available on your system

**Lines 489-684**: Multiple `create_cutout()` implementations
- **Original**: White background handling with TIFF/RGBA output
- **Modification 1**: Black background handling with near-black pixel cleanup
- **Modification 2**: PNG with alpha channel preservation
- See inline comments to choose the appropriate version for your setup

### gsplat:
`3d_insect_reconstruction/gsplat_ins/examples/simple_trainer.py
3d_insect_reconstruction/gsplat_ins/examples/datasets/colmap.py`\
- Automatic PNG alpha channel detection and usage
- Random background generation during training to eliminate floaters
- Improved reconstruction quality for masked specimens

## Usage

See in 
`3d_insect_reconstruction/script/reconstuction_sample_code.bash`

Some part in `reconstuction_sample_code.bash` can be replaced using `3d_insect_reconstruction/script/cutout_to_colmap.py`

## Installation
Follow the requirement of scAnt and gsplat

