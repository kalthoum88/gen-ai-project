"""Test setup.

* Puts the project root on sys.path so `import src...` and `import evaluation` work.
* If sentence-transformers / google-genai are NOT installed (e.g. on a laptop without the
  heavy dependencies) harmless stubs are registered so the offline tests can still import
  src.rag.  When the real packages are installed they are used untouched.
"""
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _install_stubs() -> None:
    try:
        import sentence_transformers  # noqa: F401
    except ImportError:
        mod = types.ModuleType("sentence_transformers")
        mod.SentenceTransformer = type("SentenceTransformer", (), {})
        sys.modules["sentence_transformers"] = mod
    try:
        from google import genai  # noqa: F401
        from google.genai import errors  # noqa: F401
    except ImportError:
        google = sys.modules.get("google") or types.ModuleType("google")
        genai = types.ModuleType("google.genai")
        errors = types.ModuleType("google.genai.errors")
        errors.APIError = type("APIError", (Exception,), {})
        genai.errors = errors
        genai.Client = type("Client", (), {})
        google.genai = genai
        sys.modules.update({"google": google, "google.genai": genai, "google.genai.errors": errors})


_install_stubs()


# tests/manual/*.py are demo scripts (they print results, some call the Gemini API).
# Run them one by one, e.g. `python tests/manual/test_engine.py`; pytest must not collect them.
collect_ignore_glob = ["manual/*"]
