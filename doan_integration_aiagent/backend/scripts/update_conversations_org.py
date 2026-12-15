"""
Script to update conversations.py endpoints to use org_id dependency
"""
import re

# Read file
with open('d:/chatbot_integrate_for_ecommerce/backend/app/api/v1/conversations.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Pattern 1: Replace current_user.organization_id with org_id (except in comments)
content = re.sub(
    r'(?<!#.*)current_user\.organization_id',
    'org_id',
    content
)

# Pattern 2: Add org_id parameter to endpoints that don't have it yet
# Find all async def functions
def add_org_id_param(match):
    func_def = match.group(0)
    # Check if already has org_id
    if 'org_id:' in func_def or 'org_id =' in func_def:
        return func_def
    
    # Check if has current_user
    if 'current_user: User = Depends(require_auth)' in func_def:
        # Add org_id before current_user
        func_def = func_def.replace(
            'current_user: User = Depends(require_auth)',
            'org_id: UUID = Depends(get_current_org_id),\n    current_user: User = Depends(require_auth)'
        )
        # Add request parameter if not exists
        if 'request: Request' not in func_def:
            # Find first parameter after async def name
            func_def = re.sub(
                r'(async def \w+\(\s*)',
                r'\1request: Request,\n    ',
                func_def
            )
    return func_def

# Apply to all function definitions
content = re.sub(
    r'async def \w+\([^)]+current_user: User = Depends\(require_auth\)[^)]*\):',
    add_org_id_param,
    content,
    flags=re.DOTALL
)

# Write back
with open('d:/chatbot_integrate_for_ecommerce/backend/app/api/v1/conversations.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("✅ Updated conversations.py")
