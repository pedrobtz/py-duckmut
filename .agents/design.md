# Design

The design of `pytest-duckmut` is part of the `duckmut` design, which covers
both repositories and is the single source of truth:
<https://github.com/pedrobtz/duckmut/blob/main/.agents/design.md>

Edit it there, never here. The sections that concern this repository most:

- §5, Layer A: mutating the parsed query from Python
- §6: the run (hook, record, mutate, judge, report)
- §15: the contract with the extension, and how it is loaded

The order of work is in the same place, in
<https://github.com/pedrobtz/duckmut/blob/main/.agents/roadmap.md>. Stages 0
and 5 land here.
