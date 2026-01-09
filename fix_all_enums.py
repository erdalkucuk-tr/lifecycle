import os
import re

def fix_all_enums(directory):
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith('.py'):
                filepath = os.path.join(root, file)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # Fix Enum members with leading underscores
                    # Example: _FREE = "FREE" -> FREE = "FREE"
                    # We match a line that starts with spaces, followed by _[A-Z0-9_]+ = 
                    new_content = re.sub(r'(class\s+\w+\(.*Enum\):.*?)^\s+_([A-Z0-9_]+)\s*=', r'\1    \2 =', content, flags=re.MULTILINE | re.DOTALL)
                    
                    # Wait, the multiline + dotall might be tricky. Let's do it line by line inside Enum blocks
                    lines = content.splitlines()
                    in_enum = False
                    changed = False
                    new_lines = []
                    for line in lines:
                        if re.match(r'^class\s+\w+\(.*Enum\):', line):
                            in_enum = True
                            new_lines.append(line)
                            continue
                        
                        if in_enum:
                            if line.strip() == "" or line.strip().startswith("#"):
                                new_lines.append(line)
                                continue
                            if not line.startswith(" ") and not line.startswith("\t"):
                                in_enum = False
                                new_lines.append(line)
                                continue
                            
                            # We are inside an Enum, fix members
                            match = re.match(r'^(\s+)_([A-Z0-9_]+)(\s*=\s*.*)$', line)
                            if match:
                                new_lines.append(f"{match.group(1)}{match.group(2)}{match.group(3)}")
                                changed = True
                            else:
                                new_lines.append(line)
                        else:
                            new_lines.append(line)
                    
                    if changed:
                        with open(filepath, 'w', encoding='utf-8') as f:
                            f.write("\n".join(new_lines) + "\n")
                        print(f"Fixed Enums in {filepath}")
                except Exception as e:
                    pass

if __name__ == "__main__":
    fix_all_enums("d:/lifecycle")
