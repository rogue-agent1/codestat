# codestat

Source code statistics and complexity metrics. Supports 40+ languages.

## Usage

```bash
python3 codestat.py count .                 # lines by language
python3 codestat.py complexity . -n 10     # top complex functions
python3 codestat.py top . -n 20            # largest files
```

## Features

- Line counting (code, blank, total) by language
- 40+ language detection
- Cyclomatic complexity analysis (Python, JS/TS)
- Risk indicators (🟢 🟡 🔴)
- Largest file finder
- Auto-skips .git, node_modules, __pycache__
- Zero dependencies
