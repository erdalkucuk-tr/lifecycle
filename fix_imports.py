import os
import re

def fix_pydantic_imports(directory):
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file == 'environment_variables.py':
                filepath = os.path.join(root, file)
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Check if it's already fixed
                if 'from pydantic_settings import BaseSettings' in content:
                    continue
                
                # 1. Handle multi-line import in parenthesis
                if 'BaseSettings' in content:
                    # Replace BaseSettings in the pydantic import block
                    new_content = re.sub(r'(from pydantic import \(.*?)BaseSettings,\s*(.*?\))', r'from pydantic_settings import BaseSettings\n\1\2', content, flags=re.DOTALL)
                    
                    # 2. Handle single-line import
                    new_content = re.sub(r'from pydantic import (.*?)BaseSettings(.*?)$', r'from pydantic_settings import BaseSettings\nfrom pydantic import \1\2', new_content, flags=re.MULTILINE)
                    
                    # Cleanup: if 'from pydantic import (, )' is left empty
                    new_content = re.sub(r'from pydantic import \(\s*\)\n', '', new_content)
                    
                    if new_content != content:
                        with open(filepath, 'w', encoding='utf-8') as f:
                            f.write(new_content)
                        print(f"Fixed {filepath}")

if __name__ == "__main__":
    fix_pydantic_imports("d:/lifecycle")
