import torch
print(torch.cuda.is_available())         # Must print: True
print(torch.cuda.get_device_name(0))     # Must print: NVIDIA GeForce RTX 4060
print(torch.cuda.get_device_properties(0).total_memory // 1024**3)  # Must print: 8