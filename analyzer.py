import ast
import os
import re

def analyze_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    tree = ast.parse(content)
    
    findings = []
    
    # Check for long functions and missing type hints
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
            # Function length
            num_lines = node.end_lineno - node.lineno
            if num_lines > 50:
                findings.append(f"Function `{node.name}` is {num_lines} lines long (should be split).")
            
            # Type hints
            if not node.returns and node.name != '__init__':
                findings.append(f"Function `{node.name}` is missing return type hint.")
            for arg in node.args.args:
                if arg.arg != 'self' and not arg.annotation:
                    findings.append(f"Function `{node.name}` argument `{arg.arg}` is missing type hint.")
                    
        # Error handling gaps
        elif isinstance(node, ast.ExceptHandler):
            # bare except
            if node.type is None:
                findings.append(f"Bare `except:` at line {node.lineno}.")
            # except Exception: pass
            elif isinstance(node.type, ast.Name) and node.type.id == 'Exception':
                if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                    findings.append(f"`except Exception:` with `pass` at line {node.lineno}.")
                elif len(node.body) == 1 and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Call):
                    # checking for print
                    if isinstance(node.body[0].value.func, ast.Name) and node.body[0].value.func.id == 'print':
                        findings.append(f"`except Exception:` only prints the error at line {node.lineno}.")

    # Check for hard-coded values (regex based)
    lines = content.splitlines()
    for i, line in enumerate(lines):
        # basic checks for URLs or secrets not using env vars
        if re.search(r'="http(s)?://', line) or re.search(r"='http(s)?://", line):
            findings.append(f"Hard-coded URL at line {i+1}: `{line.strip()}`")
        if re.search(r'="[0-9]{1,3}\.[0-9]{1,3}', line) or re.search(r"='[0-9]{1,3}\.[0-9]{1,3}", line):
            findings.append(f"Hard-coded IP address at line {i+1}: `{line.strip()}`")
        if re.search(r'api_key\s*=\s*["\'][a-zA-Z0-9]+["\']', line.lower()):
            findings.append(f"Hard-coded API key at line {i+1}: `{line.strip()}`")
            
    return findings

def main():
    base_dir = r"C:\PROJECTS\intelliroute\backend\app"
    for root, dirs, files in os.walk(base_dir):
        for file in files:
            if file.endswith('.py') and not root.endswith('tests'):
                filepath = os.path.join(root, file)
                rel_path = os.path.relpath(filepath, base_dir)
                try:
                    findings = analyze_file(filepath)
                    if findings:
                        print(f"--- {rel_path} ---")
                        for f in findings:
                            print(f"- {f}")
                except Exception as e:
                    print(f"Error parsing {rel_path}: {e}")

if __name__ == '__main__':
    main()
