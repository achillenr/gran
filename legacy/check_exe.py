from pathlib import Path

# Let's inspect test_stdlib.exe to see why it had 'return 1'
with open('test_stdlib.exe', 'rb') as f:
    data = f.read()

target = 512 + 1736
# Let's print the first 60 bytes of gran:
print(data[target:target+60].hex())
