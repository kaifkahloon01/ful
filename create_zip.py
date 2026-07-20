import zipfile
import os

# Create ZIP file with sample accounts
with zipfile.ZipFile('sample_accounts.zip', 'w') as zf:
    zf.write('sample_accounts.json')
    zf.write('sample_accounts.txt')
    zf.write('sample_mixed.txt')

print("ZIP file created successfully!")
