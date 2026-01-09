import os
import re

def fix_parameters_py(directory):
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file == 'parameters.py':
                filepath = os.path.join(root, file)
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Remove leading underscores from Enum members
                # Example: _DNA = "dna" -> DNA = "dna"
                # We also need to fix occurrences like ParameterCategory._DNA -> ParameterCategory.DNA 
                # but wait, the error said it was looking for DNA and found _DNA.
                # So the code is ALREADY using DNA (without underscore) but the definition has underscore.
                
                # 1. Fix definition: _DNA = "dna" -> DNA = "dna"
                # Only if it's inside an Enum class
                new_content = re.sub(r'^\s+_([A-Z_]+)\s*=\s*', r'    \1 = ', content, flags=re.MULTILINE)
                
                if new_content != content:
                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write(new_content)
                    print(f"Fixed Enum members in {filepath}")

if __name__ == "__main__":
    fix_parameters_py("d:/lifecycle")
