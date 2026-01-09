import os

def fix_orm_mode(directory):
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith('.py'):
                filepath = os.path.join(root, file)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    if 'orm_mode' in content:
                        new_content = content.replace('from_attributes = True', 'from_attributes = True')
                        # Also handle other cases if any
                        new_content = new_content.replace('from_attributes = False', 'from_attributes = False')
                        
                        if new_content != content:
                            with open(filepath, 'w', encoding='utf-8') as f:
                                f.write(new_content)
                            print(f"Fixed orm_mode in {filepath}")
                except:
                    pass

if __name__ == "__main__":
    fix_orm_mode("d:/lifecycle")
