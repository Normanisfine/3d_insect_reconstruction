#!/bin/bash

# Define paths
RAW_DATA_DIR="/insect_dataset"
IMAGE_DIR="/images"
COLMAP_DIR="/colmap"

DATABASE_PATH="${COLMAP_DIR}/database.db"
SPARSE_DIR="${COLMAP_DIR}/sparse"

GSPLAT_OUTPUT="/gsplat_output"


# Step 1: Focus stacking and masking
# ft - edge detecttion
# st - saturation, more wholes
python 3d_insect_reconstruction/scAnt/processStack.py -p ${RAW_DATA_DIR} -s True -f True -t 5.0 -m True -hf True -hf_st 40 -hf_ft 10 -c True 

# After this, organize the stacked images into a folder: IMAGE_DIR
# For organizaiton and colmap, you can use the cutput_to_colmap.py script

# Step 2: COLMAP
colmap feature_extractor \
    --database_path ${DATABASE_PATH} \
    --image_path ${IMAGE_DIR} \
    --ImageReader.camera_model PINHOLE \
    --SiftExtraction.use_gpu 1 # 0 for CPU

colmap exhaustive_matcher \
    --database_path ${DATABASE_PATH} \
    --SiftMatching.use_gpu 1 # 0 for CPU

colmap mapper \
    --database_path ${DATABASE_PATH} \
    --image_path ${IMAGE_DIR} \
    --output_path ${SPARSE_DIR} \
    --Mapper.ba_use_gpu 1 # 0 for CPU

# Step 3: GSPLAT

# mcmc & random bkgd
python 3d_insect_reconstruction/gsplat_ins/examples/simple_trainer.py mcmc \
    --data_dir ${COLMAP_DIR} \
    --result_dir ${GSPLAT_OUTPUT} \
    --data_factor 1 \
    --max_steps 30000 \
    --save_ply \
    --random_bkgd \
    --disable_viewer
# if use --data_factor 2, resample earlier as shown in gsplat
