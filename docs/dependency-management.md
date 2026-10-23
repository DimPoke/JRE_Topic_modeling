# Dependency management

## Why Intel macOS needs its own lock file

The repository-root `requirements.txt` was produced from a Windows environment
with `pip freeze`. Its package list is intentionally retained as-is, with only
its encoding converted from UTF-16 to UTF-8. It contains the complete
transitive dependency graph, Windows-only packages such as `pywinpty`, and
releases that do not provide Python 3.11 wheels for Intel macOS.

During Intel macOS setup, the following incompatibilities were confirmed:

| Package | Windows snapshot | Intel macOS pin | Reason |
| --- | ---: | ---: | --- |
| `torch` | 2.14.0 | 2.2.2 | 2.2.2 is the newest available Intel macOS wheel. |
| `onnxruntime` | 1.31.0 | 1.23.2 | 1.31.0 has no matching Intel macOS wheel. |
| `numba` | 0.67.0 | 0.61.2 | The newer release requires an unavailable `llvmlite` wheel. |
| `llvmlite` | 0.49.0 | 0.44.0 | 0.49.0 attempts a local LLVM/CMake build. |
| `numpy` | 2.4.6 | 1.26.4 | PyTorch 2.2.2 uses the NumPy 1.x ABI. |
| `ml-dtypes` | 0.6.0 | 0.5.4 | 0.6.0 requires NumPy 2.x. |
| `pyarrow` | 25.0.1 | 25.0.1 | 26.0.0 requires NumPy 2 at import time. |
| `pywinpty` | 3.0.5 | excluded | Windows-only package. |

## File layout

- `requirements.txt` is the original Windows package snapshot, now encoded as
  UTF-8. Its package list has not been changed.
- `requirements/base.in` contains direct project dependencies shared across
  platforms.
- `requirements/macos-intel.in` adds compatibility constraints for Intel macOS.
- `requirements/macos-intel.txt` is the fully resolved Intel macOS lock file.
  It is generated on an Intel Mac and should not be edited by hand.

## Intel macOS setup

Use Python 3.11, then create and activate an isolated environment. With Conda:

```bash
conda create --prefix .venv python=3.11 pip -y
conda activate ./.venv
python -m pip install -r requirements/macos-intel.txt
python -m pip check
```

For VS Code notebooks, select the interpreter from `.venv` or register it as a
kernel:

```bash
python -m ipykernel install --prefix .venv \
  --name globaldata \
  --display-name "Python 3.11 (GlobalData)"
```

## Updating dependencies

Do not run `pip freeze > requirements.txt`. Edit the relevant `.in` file and
regenerate the lock on an Intel Mac:

```bash
python -m pip install pip-tools
pip-compile requirements/macos-intel.in \
  --output-file requirements/macos-intel.txt \
  --strip-extras
```

After generating it, recreate a clean environment and validate imports used by
the pipeline and notebooks.

## Adding Windows support

When Windows support is revisited, add `requirements/windows.in` that includes
`base.in` and contains only Windows-specific constraints, then compile
`requirements/windows.txt` on Windows. Test both lock files in a CI matrix with
Python 3.11. This keeps one shared list of intentional dependencies while
allowing platform-specific wheels and transitive versions.
