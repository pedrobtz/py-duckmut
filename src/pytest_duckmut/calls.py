"""The function that takes the place of one of DuckDB's.

DuckDB looks up a table it does not know among the variables of the Python code that
called it. So the original is called by a line that has the caller's own variables,
which needs no change to a setting. With `python_scan_all_frames` DuckDB looks at the
code here too, so every name here is one that nobody gives a table.
"""

import functools as _duckmut_functools
import sys as _duckmut_sys

_duckmut_line = compile("_duckmut_run()", "", "eval")


def _duckmut_wrapper(_duckmut_original, _duckmut_look):
    """`look` gets the arguments before the call.

    It answers with what to call instead, or None, and with a function that gets the
    error, or None, after the call.
    """

    @_duckmut_functools.wraps(_duckmut_original)
    def _duckmut_call(*_duckmut_args, **_duckmut_kwargs):
        __tracebackhide__ = True
        _duckmut_run, _duckmut_done = _duckmut_look(_duckmut_args, _duckmut_kwargs)
        _duckmut_caller = _duckmut_sys._getframe(1)
        # A warning or traceback names the caller's line.
        _duckmut_code = _duckmut_line.replace(
            co_filename=_duckmut_caller.f_code.co_filename,
            co_firstlineno=_duckmut_caller.f_lineno or 1,
        )
        _duckmut_run = _duckmut_run or _duckmut_functools.partial(
            _duckmut_original, *_duckmut_args, **_duckmut_kwargs
        )
        _duckmut_names = {**_duckmut_caller.f_locals, "_duckmut_run": _duckmut_run}
        try:
            _duckmut_result = eval(_duckmut_code, _duckmut_caller.f_globals, _duckmut_names)
        except Exception as _duckmut_error:
            _duckmut_done(_duckmut_error)
            # Or a test that keeps the error keeps the connection open.
            _duckmut_names.clear()
            del _duckmut_args, _duckmut_kwargs, _duckmut_run, _duckmut_done, _duckmut_caller
            raise
        _duckmut_done(None)
        return _duckmut_result

    return _duckmut_call
