import os 
IGNORE = {".git", "__pycache__", "venv", ".venv", "env", "node_modules"}


def print_tree(root_dir, prefix="", out_lines=None):
  if out_lines is None:
    out_lines = []
  entries = sorted(
      [e for e in os.listdir(root_dir) if e not in IGNORE],
      key=lambda x: (not os.path.isdir(os.path.join(root_dir, x)), x.lower()),
  )
  for idx, entry in enumerate(entries):
    path = os.path.join(root_dir, entry)
    is_last = idx == len(entries) - 1
    connector = "└── " if is_last else "├── "
    out_lines.append(f"{prefix}{connector}{entry}")
    if os.path.isdir(path):
      extension = "    " if is_last else "│   "
      print_tree(path, prefix + extension, out_lines)
  return out_lines


lines = [os.path.basename(os.path.abspath(".")) + "/"] + print_tree(".")
with open("tree.txt", "w", encoding="utf-8") as f:
  f.write("\n".join(lines))
print("\n".join(lines))