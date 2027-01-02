import time

blocks = []

print("Memory allocation starts in 10 seconds")
time.sleep(10)

for i in range(12):
    blocks.append(b"x" * (8 * 1024 * 1024))
    print(f"Allocated: {(i + 1) * 8} MiB")
    time.sleep(3)

print("Memory allocation completed")
time.sleep(15)
