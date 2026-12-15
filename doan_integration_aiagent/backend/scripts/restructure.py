import re
import sys

file_path = 'd:/chatbot_integrate_for_ecommerce/docs/usecase-description.md'

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Separate the file into part A (before section 5), part B (section 5), part C (after section 5)
match = re.search(r'(## 5\. Bảng Mô Tả Chi Tiết Use Case\s*---\s*)(.*?)(### 5\.2 Danh Sách Tóm Tắt)', content, flags=re.DOTALL)
if not match:
    print("Could not find sections!")
    sys.exit(1)

part_a = content[:match.start(2)]
part_b_raw = match.group(2)
part_c = content[match.start(3):]

# Split part B by the markdown horizontal rule that precedes each UC
# We will split by `\n---\n\n### UC-` but keep the `### UC-`
blocks_raw = re.split(r'\n---\s+(?=### UC-)', part_b_raw)

uc_blocks = [b.strip() for b in blocks_raw if b.strip()]

core_uc_ids = ['UC-06', 'UC-12', 'UC-16', 'UC-19', 'UC-22']
core_blocks = []
other_blocks = []

for block in uc_blocks:
    uc_id_match = re.search(r'### (UC-\d+)', block)
    if uc_id_match:
        uc_id = uc_id_match.group(1)
        if uc_id in core_uc_ids:
            core_blocks.append(block)
        else:
            other_blocks.append(block)
    else:
        # If it doesn't match UC-, maybe it's introductory text?
        core_blocks.append(block)

print(f"Found {len(core_blocks)} core blocks and {len(other_blocks)} other blocks.")

new_part_b = '\n\n---\n\n'.join(core_blocks) + '\n\n---\n\n'

appendix = '## Phụ lục: Các Use Case Chi Tiết Khác\n\n'
appendix += '\n\n---\n\n'.join(other_blocks)
appendix += '\n'

new_content = part_a + new_part_b + part_c + '\n\n---\n\n' + appendix

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(new_content)

print('Successfully restructured use cases.')
