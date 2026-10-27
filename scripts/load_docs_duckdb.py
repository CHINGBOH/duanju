"""兼容旧脚本：自动转发到全新 DuckDB 知识库工具 scripts/kb.py。

用法：
  python scripts/load_docs_duckdb.py              # 等价于 python scripts/kb.py stats
  python scripts/load_docs_duckdb.py 雷雨         # 等价于 python scripts/kb.py find 雷雨
"""

import sys
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KB_PY = ROOT / "scripts" / "kb.py"
PYTHON = sys.executable

if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        cmd = [PYTHON, str(KB_PY), "stats"]
    elif args[0].startswith("-"):
        cmd = [PYTHON, str(KB_PY)] + args
    else:
        cmd = [PYTHON, str(KB_PY), "find"] + args
    
    sys.exit(subprocess.call(cmd))
