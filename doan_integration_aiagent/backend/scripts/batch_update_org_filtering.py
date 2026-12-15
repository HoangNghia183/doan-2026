"""
Batch update all API files to use org_id dependency
"""
import os
import re

# Files to update
FILES = [
    'd:/chatbot_integrate_for_ecommerce/backend/app/api/v1/products.py',
    'd:/chatbot_integrate_for_ecommerce/backend/app/api/v1/prompts.py',
    'd:/chatbot_integrate_for_ecommerce/backend/app/api/v1/canned_responses.py',
    'd:/chatbot_integrate_for_ecommerce/backend/app/api/v1/knowledge_base.py',
    'd:/chatbot_integrate_for_ecommerce/backend/app/api/v1/business_hours.py',
    'd:/chatbot_integrate_for_ecommerce/backend/app/api/v1/analytics.py',
    'd:/chatbot_integrate_for_ecommerce/backend/app/api/v1/customers.py',
]

def update_file(filepath):
    """Update a single file"""
    if not os.path.exists(filepath):
        print(f"⏭️  Skipped {os.path.basename(filepath)} - file not found")
        return False
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original_content = content
    changes = []
    
    # 1. Add imports if not present
    if 'from fastapi import' in content and 'Request' not in content.split('from fastapi import')[1].split('\n')[0]:
        content = content.replace(
            'from fastapi import',
            'from fastapi import Request, ',
            1
        )
        changes.append('Added Request import')
    
    if 'from app.core.org_context import get_current_org_id' not in content:
        # Find where to insert
        if 'from app.core.auth import require_auth' in content:
            content = content.replace(
                'from app.core.auth import require_auth',
                'from app.core.auth import require_auth\nfrom app.core.org_context import get_current_org_id'
            )
            changes.append('Added org_context import')
    
    # 2. Replace current_user.organization_id with org_id (not in comments)
    pattern = r'(?<!#.*)(?<!")current_user\.organization_id(?!")'
    if re.search(pattern, content):
        content = re.sub(pattern, 'org_id', content)
        changes.append('Replaced current_user.organization_id with org_id')
    
    # 3. Add org_id parameter to functions with current_user but no org_id
    # Find all async def with current_user but no org_id
    def add_org_param(match):
        func_text = match.group(0)
        if 'org_id' in func_text:
            return func_text  # Already has org_id
        
        # Add org_id before current_user
        func_text = func_text.replace(
            'current_user: User = Depends(require_auth)',
            'org_id: UUID = Depends(get_current_org_id),\n    current_user: User = Depends(require_auth)'
        )
        
        # Add request parameter at the beginning if not present
        if 'request: Request' not in func_text and 'req: Request' not in func_text:
            # Find the opening parenthesis after function name
            func_text = re.sub(
                r'(async def \w+\(\s*)',
                r'\1request: Request,\n    ',
                func_text
            )
        
        return func_text
    
    # Match function definitions with current_user
    pattern = r'async def \w+\([^)]*current_user: User = Depends\(require_auth\)[^)]*\):'
    updated = re.sub(pattern, add_org_param, content)
    
    if updated != content:
        content = updated
        changes.append('Added org_id parameter to functions')
    
    # Write back if changed
    if content != original_content:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Updated {os.path.basename(filepath)}: {', '.join(changes)}")
        return True
    else:
        print(f"⏭️  No changes needed for {os.path.basename(filepath)}")
        return False

# Update all files
print("🔄 Updating API files to use org_id dependency...\n")
updated_count = 0

for filepath in FILES:
    if update_file(filepath):
        updated_count += 1
    print()

print(f"\n✅ Updated {updated_count}/{len(FILES)} files")
