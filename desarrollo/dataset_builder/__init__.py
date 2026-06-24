"""PRONOSEQ dataset builder.

Reconstructs the IS15d feature dataset (PICO-style columns) from the raw data
downloaded into ``data/`` by the PRONOSEQ downloaders. Pure feature logic lives in
``local``/``indices``/``sst``/``blocking``; ``build`` orchestrates the merge into the
final daily dataset, with ``full`` / ``append-last`` / ``reprocess`` modes and cached
climatologies for cheap incremental runs.

See ``DECISIONES.md`` for the scope decisions (hybrid coverage, dropped columns, clean
semantics) that distinguish this dataset from the client's original ``PRONOSEQ_dataset_PICO.csv``.
"""
