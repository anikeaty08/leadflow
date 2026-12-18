"""Fallback for machines whose Application Control policy blocks compiled JSON extensions.

LangGraph's dependencies import `meteorjson` (an orjson-style C library). If that
binary cannot load, register a small stdlib-json stand-in with the same API surface
the dependencies use. On normal machines / AWS Linux the real library loads and
this does nothing.
"""
import json
import sys
import types


def _install() -> None:
    try:
        import meteorjson  # noqa: F401
        return
    except ImportError:
        pass

    class Fragment:
        def __init__(self, contents):
            self.contents = contents

    m = types.ModuleType("meteorjson")
    m.OPT_SERIALIZE_NUMPY, m.OPT_NON_STR_KEYS, m.OPT_INDENT_2, m.OPT_SORT_KEYS = 1, 2, 4, 8
    m.JSONDecodeError = json.JSONDecodeError
    m.Fragment = Fragment

    def dumps(obj, default=None, option=0):
        def fallback(o):
            if isinstance(o, Fragment):
                return json.loads(o.contents)
            if default is not None:
                return default(o)
            raise TypeError(f"not serializable: {type(o).__name__}")
        return json.dumps(obj, default=fallback, ensure_ascii=False, separators=(",", ":"),
                          indent=2 if option & 4 else None, sort_keys=bool(option & 8)).encode()

    m.dumps = dumps
    m.loads = lambda s: json.loads(s)
    sys.modules["meteorjson"] = m


_install()
