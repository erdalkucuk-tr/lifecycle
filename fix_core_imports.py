import os
import re

def fix_imports_and_paths(root_dir):
    print(f"Starting deep fix in: {root_dir}")
    fixed_count = 0
    for root, dirs, files in os.walk(root_dir):
        depth = root.replace(root_dir, '').count(os.sep)
        
        # Calculate how many ".." we need to reach root_dir from this root
        # If we are in 'services', depth is 1. path to root is ".."
        # If we are in 'services/sub', depth is 2. path to root is "..", ".."
        correct_path_parts = ['".."'] * depth
        correct_path_str = ", ".join(correct_path_parts)

        for file in files:
            if file.endswith('.py'):
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    original_content = content
                    
                    # 1. Fix imports
                    content = re.sub(r'from shared\.', 'from internal.', content)
                    content = re.sub(r'import shared\.', 'import internal.', content)
                    
                    # 2. Fix sys.path for standalone mode if it was monorepo-style
                    # Look for: sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
                    # Replace with correct depth
                    if depth > 0:
                        # This regex seeks problematic double-dots in sys.path
                        # We want to replace paths that go BEYOND the service root
                        # E.g., in a service/ file, "..", ".." goes to parent of service.
                        pattern = r'os\.path\.join\(os\.path\.dirname\(__file__\), "\.\.", "\.\."\)'
                        content = re.sub(pattern, f'os.path.join(os.path.dirname(__file__), {correct_path_str})', content)
                        
                        # Handle cases with single quotes
                        pattern_sq = r"os\.path\.join\(os\.path\.dirname\(__file__\), '\.\.', '\.\.'\)"
                        content = re.sub(pattern_sq, f"os.path.join(os.path.dirname(__file__), {correct_path_str})", content)

                    # 3. Fix docstrings/comments mentioning shared/
                    content = re.sub(r'shared/', 'internal/', content)
                    
                    if content != original_content:
                        with open(file_path, 'w', encoding='utf-8') as f:
                            f.write(content)
                        print(f"✅ Deep Fixed: {file_path}")
                        fixed_count += 1
                except Exception as e:
                    print(f"❌ Error in {file_path}: {e}")
    print(f"Finished. Total files deep fixed: {fixed_count}")

if __name__ == "__main__":
    fix_imports_and_paths(r'd:\lifecycle\lifecycle-core')
