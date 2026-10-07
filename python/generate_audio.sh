#!/bin/bash
#SBATCH --job-name=hexsporia_audio
#SBATCH --output=slurm_logs/%x_%j.out
#SBATCH --error=slurm_logs/%x_%j.err
#SBATCH --time=0-02:00
#SBATCH --partition=teaching --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G

set -e

# Prevent ~/.local packages from conflicting with the conda environment
export PYTHONNOUSERSITE=1

mkdir -p slurm_logs

echo "=========================================="
echo "Job $SLURM_JOB_ID running on $(hostname)"
echo "Using Python: $(which python)"
echo "Working Dir:  $(pwd)"
echo "=========================================="

python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()} | Device: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"None\"}')"

TARGET="${1:-all}"

if [ "$TARGET" = "sfx" ] || [ "$TARGET" = "all" ]; then
    echo "--> Generating Sound Effects..."
    srun python python/generate_sfx.py
fi

if [ "$TARGET" = "bgm" ] || [ "$TARGET" = "all" ]; then
    echo "--> Generating Background Music..."
    srun python python/generate_bgm.py
fi

echo "=========================================="
echo "Audio generation complete!"
echo "=========================================="