#!/usr/bin/env bash
# 从独立环境导入实际构建的包，避免仓库源码或可编辑安装遮住错误。
set -euo pipefail

uv build --no-create-gitignore --out-dir "$1"
dist=$(cd "$1" && pwd)
version=$(uv version --short)
shopt -s nullglob dotglob
files=("$dist"/*)
if [[ ${#files[@]} -ne 2 ]]; then
  echo "分发目录应只包含 wheel 和 sdist，实际文件为 ${files[*]}" >&2
  exit 1
fi
for file in "$dist/maibot_plugin_sdk-$version-py3-none-any.whl" "$dist/maibot_plugin_sdk-$version.tar.gz"; do
  echo "检查 $file"
  test -f "$file"
  uv run --no-project --isolated --with "$file" python -I - "$version" <<'PY'
from importlib.metadata import version
from pathlib import Path
import sys

import maibot_sdk

expected = sys.argv[1]
installed = version("maibot-plugin-sdk")
print(f"{maibot_sdk.__file__}  metadata={installed}  __version__={maibot_sdk.__version__}")
if not (installed == maibot_sdk.__version__ == expected):
    raise ValueError(f"分发包版本与 pyproject.toml 的 {expected} 不一致")
if not Path(maibot_sdk.__file__).with_name("py.typed").is_file():
    raise FileNotFoundError("分发包缺少 maibot_sdk/py.typed")
PY
done
