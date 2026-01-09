import os

def fix_pydantic_imports(directory):
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file == 'environment_variables.py':
                filepath = os.path.join(root, file)
                with open(filepath, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                
                new_lines = []
                skip = 0
                for i, line in enumerate(lines):
                    if skip > 0:
                        skip -= 1
                        continue
                    
                    if 'def assemble_db_connection' in line:
                        new_lines.append(line)
                        new_lines.append('        if isinstance(v, str):\n')
                        new_lines.append('            return v\n')
                        new_lines.append('        user = values.get("POSTGRES_USER")\n')
                        new_lines.append('        password = values.get("POSTGRES_PASSWORD")\n')
                        new_lines.append('        host = values.get("POSTGRES_SERVER")\n')
                        new_lines.append('        port = values.get("POSTGRES_PORT") or 5432\n')
                        new_lines.append('        db = values.get("POSTGRES_DB") or ""\n')
                        new_lines.append('        return f"postgresql+asyncpg://{user}:{password}@{host}:{port}/{db}"\n')
                        
                        # Find where this block ends (looking for the next def or @)
                        j = i + 1
                        while j < len(lines) and not (lines[j].strip().startswith('def ') or lines[j].strip().startswith('@')):
                            j += 1
                        skip = j - i - 1
                    else:
                        new_lines.append(line)
                
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.writelines(new_lines)
                print(f"Fixed {filepath}")

if __name__ == "__main__":
    fix_pydantic_imports("d:/lifecycle")
