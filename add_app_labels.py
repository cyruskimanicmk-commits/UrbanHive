#!/usr/bin/env python
"""Script to add app_label to all models in modules/rems/core/models that don't have it."""
import os
import re
from pathlib import Path

def add_app_label_to_file(file_path):
    """Add app_label to all Meta classes in a file that don't have it."""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Find all Meta classes
    meta_pattern = r'(class Meta:.*?)(\n    [a-zA-Z_])'
    
    def add_app_label(match):
        meta_block = match.group(1)
        next_line = match.group(2)
        
        # Check if app_label already exists
        if 'app_label' in meta_block:
            return match.group(0)
        
        # Add app_label before the closing of Meta class
        # Find the last line of the Meta class (before the blank line or next class)
        lines = meta_block.split('\n')
        last_line_idx = len(lines) - 1
        
        # Find the indentation level
        indent = '    '  # Default 4 spaces
        for line in lines:
            if line.strip() and not line.strip().startswith('class Meta:'):
                indent = line[:len(line) - len(line.lstrip())]
                break
        
        # Add app_label before closing
        if lines[-1].strip() == '':
            lines.insert(-1, f'{indent}app_label = "core"')
        else:
            lines.append(f'{indent}app_label = "core"')
        
        return '\n'.join(lines) + next_line
    
    # More precise pattern: match Meta class blocks
    pattern = r'(class Meta:\s*\n(?:(?:    |\t).*\n)*?)(?=\n(?:    |\t)[a-zA-Z_]|\n\n|\Z)'
    
    new_content = content
    # Find all Meta classes and check if they need app_label
    meta_matches = list(re.finditer(r'class Meta:.*?(?=\n\n|\n    [a-zA-Z_]|\Z)', content, re.DOTALL))
    
    for match in reversed(meta_matches):  # Process in reverse to maintain positions
        meta_block = match.group(0)
        if 'app_label' not in meta_block and 'abstract = True' not in meta_block:
            # Add app_label
            lines = meta_block.split('\n')
            # Find the last non-empty line
            last_idx = len(lines) - 1
            while last_idx >= 0 and not lines[last_idx].strip():
                last_idx -= 1
            
            if last_idx >= 0:
                indent = lines[last_idx][:len(lines[last_idx]) - len(lines[last_idx].lstrip())]
                lines.insert(last_idx + 1, f'{indent}app_label = "core"')
                new_meta = '\n'.join(lines)
                new_content = new_content[:match.start()] + new_meta + new_content[match.end():]
    
    if new_content != content:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        print(f"Updated {file_path}")
        return True
    return False

def main():
    core_models_dir = Path('modules/rems/core/models')
    if not core_models_dir.exists():
        print(f"Directory {core_models_dir} not found")
        return
    
    updated_count = 0
    for py_file in core_models_dir.glob('*.py'):
        if py_file.name == '__init__.py':
            continue
        if add_app_label_to_file(py_file):
            updated_count += 1
    
    print(f"\nUpdated {updated_count} files")

if __name__ == '__main__':
    main()


