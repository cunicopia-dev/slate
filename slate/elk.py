"""ELK (the layout engine draw.io uses) running inside Python.

elkjs is plain JavaScript; it runs here in an embedded V8 (mini-racer), so
installing slate needs no Node. ELK schedules its work with setTimeout; we
give it a queue and drain it ourselves, so a batch of layouts runs to the end
synchronously.

Vendored: slate/vendor/elk.bundled.js (elkjs, EPL-2.0, see ELK-LICENSE.md).
"""
from __future__ import annotations

import atexit
import json
from functools import lru_cache
from pathlib import Path

VENDOR = Path(__file__).resolve().parent / "vendor"

_SHIM = """
var self = this; var window = undefined; var module = {exports: {}}; var exports = module.exports;
var __q = [];
var setTimeout = function (f) { __q.push(f); return __q.length; };
var clearTimeout = function () {};
function __drain() { var n = 0; while (__q.length && n < 1e7) { var f = __q.shift(); f(); n++; } return n; }
"""


@lru_cache(maxsize=1)
def _ctx():
    from py_mini_racer import MiniRacer
    ctx = MiniRacer()
    # On Python 3.13, an open V8 context hangs the interpreter at exit; close it first.
    atexit.register(ctx.close)
    ctx.eval(_SHIM)
    ctx.eval((VENDOR / "elk.bundled.js").read_text())
    ctx.eval("var __elk = new module.exports();")
    return ctx


def layout_batch(graphs: list[dict]) -> list[dict]:
    """Lay out several ELK graphs; a graph ELK rejects comes back as {"error": ...}."""
    ctx = _ctx()
    ctx.eval("var __out = null, __err = null;")
    ctx.eval("Promise.all(%s.map(function (g) { return __elk.layout(g).catch(function (e) { return {error: String(e)}; }); }))"
             ".then(function (r) { __out = JSON.stringify(r); }).catch(function (e) { __err = String(e); });" % json.dumps(graphs))
    for _ in range(10000):
        ctx.eval("__drain()")
        out = ctx.eval("__out")
        if out:
            return json.loads(out)
        err = ctx.eval("__err")
        if err:
            raise RuntimeError("ELK failed: " + err)
    raise RuntimeError("ELK did not finish")
