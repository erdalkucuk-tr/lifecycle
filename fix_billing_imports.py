import os
import re

def fix_imports_and_paths(root_dir):
    print(f"Starting deep fix in: {root_dir}")
    fixed_count = 0
    for root, dirs, files in os.walk(root_dir):
        rel_path = os.path.relpath(root, root_dir)
        depth = 0 if rel_path == '.' else rel_path.count(os.sep) + 1
        
        for file in files:
            if file.endswith('.py'):
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    original_content = content
                    
                    # 1. Fix imports from shared. to internal.
                    content = re.sub(r'from shared\.', 'from internal.', content)
                    content = re.sub(r'import shared\.', 'import internal.', content)
                    
                    # 2. Fix sys.path for standalone mode
                    if depth == 1: # routers/ or services/ or internal/
                        # Point to root (os.path.dirname(os.path.dirname(__file__)))
                        content = re.sub(r'sys\.path\.insert\(0, os\.path\.dirname\(__file__\)\)', r'sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))', content)
                        content = re.sub(r'os\.path\.join\(os\.path\.dirname\(__file__\), "\.\."\)', r'os.path.dirname(os.path.dirname(__file__))', content)
                        content = re.sub(r"os\.path\.join\(os\.path\.dirname\(__file__\), '\.\.'\)", r'os.path.dirname(os.path.dirname(__file__))', content)
                    
                    if depth == 2: # internal/config/ etc
                        content = re.sub(r'os\.path\.join\(os\.path\.dirname\(__file__\), "\.\.", "\.\."\)', r'os.path.dirname(os.path.dirname(os.path.dirname(__file__)))', content)
                        content = re.sub(r"os\.path\.join\(os\.path\.dirname\(__file__\), '\.\.', '\.\.'\)", r'os.path.dirname(os.path.dirname(os.path.dirname(__file__)))', content)

                    if content != original_content:
                        with open(file_path, 'w', encoding='utf-8') as f:
                            f.write(content)
                        print(f"✅ Fixed: {file_path}")
                        fixed_count += 1
                except Exception as e:
                    print(f"❌ Error in {file_path}: {e}")
    print(f"Finished. Total files fixed: {fixed_count}")

if __name__ == "__main__":
    fix_imports_and_paths(r'd:\lifecycle\lifecycle-billing')
