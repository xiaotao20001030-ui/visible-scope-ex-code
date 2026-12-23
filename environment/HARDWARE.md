# Original execution environment

- OS: Linux 5.15.0-119-generic, x86_64
- Python: 3.10.18
- GPU host: 8 × NVIDIA GeForce RTX 4090, 49,140 MiB reported per GPU
- NVIDIA driver: 590.44.01
- PyTorch: 2.8.0+cu128
- CUDA runtime reported by PyTorch: 12.8
- cuDNN: 9.10.2
- Generation: vLLM 0.10.2, FP16, greedy decoding, fixed model seed 20261019

The scripts generally instantiate one model per process and set a conservative GPU-memory fraction. Exact wall-clock time depends on the selected experiment and available GPU.

