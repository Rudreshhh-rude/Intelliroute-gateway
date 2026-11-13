import os

import re

import tokenize

import emoji

import subprocess



def strip_emojis(text):

    return emoji.replace_emoji(text, replace='')



def format_md_file(filepath):

    with open(filepath, 'r', encoding='utf-8') as f:

        lines = f.readlines()

    

    new_lines = []

    in_code_block = False

    

    for line in lines:

        if line.startswith('```'):

            if not in_code_block:

                in_code_block = True

                if line.strip() == '```':

                    line = '```text\n'

            else:

                in_code_block = False

            new_lines.append(line)

            continue

            

        if not in_code_block:

            line = strip_emojis(line)

            line = re.sub(r'^\s*[\*\-]\s+', '* ', line)

        

        new_lines.append(line)

        

    # Second pass: fix heading hierarchy

    # # is level 1, ## is level 2, etc.

    # We want to ensure it goes 1 -> 2 -> 3 etc without skipping

    final_lines = []

    current_level = 0

    for line in new_lines:

        match = re.match(r'^(#+)\s+(.*)', line)

        if match:

            level = len(match.group(1))

            title = match.group(2).strip()

            

            if current_level == 0:

                # First heading must be #

                level = 1

            elif level > current_level + 1:

                # Can't skip levels

                level = current_level + 1

                

            current_level = level

            line = f"{'#' * level} {title}\n"

            

        final_lines.append(line)



    with open(filepath, 'w', encoding='utf-8') as f:

        f.write("".join(final_lines))

        

def format_py_file(filepath):

    try:

        with open(filepath, 'rb') as f:

            tokens = list(tokenize.tokenize(f.readline))

        

        out = []

        last_lineno = -1

        last_col = 0

        

        for tok in tokens:

            token_type = tok.type

            token_string = tok.string

            start_line, start_col = tok.start

            end_line, end_col = tok.end

            

            if last_lineno != start_line:

                last_col = 0

            

            if start_col > last_col:

                out.append(" " * (start_col - last_col))

                

            if token_type == tokenize.COMMENT or token_type == tokenize.STRING:

                new_string = strip_emojis(token_string)

                out.append(new_string)

            else:

                out.append(token_string)

                

            last_lineno = end_line

            last_col = end_col

            

        with open(filepath, 'w', encoding='utf-8') as f:

            f.write("".join(out))

    except Exception:

        pass # Ignore parse errors (e.g. from Python 2 files or syntax errors)



def main():

    modified = []

    for root, dirs, files in os.walk('.'):

        if 'venv' in root or '.venv' in root or '__pycache__' in root or '.git' in root or 'chromadb_store' in root:

            continue

        for file in files:

            filepath = os.path.join(root, file)

            if file.endswith('.md'):

                format_md_file(filepath)

                modified.append(filepath)

            elif file.endswith('.py'):

                format_py_file(filepath)

                modified.append(filepath)

                

    # Run mdformat to standardize lists and tables

    try:

        subprocess.run(["python", "-m", "mdformat", "."], check=True, capture_output=True)

    except Exception as e:

        print(f"mdformat failed: {e}")

                    

    print("Modified files:")

    for m in modified:

        print(m)



if __name__ == '__main__':

    main()

