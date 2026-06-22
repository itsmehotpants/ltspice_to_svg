"""
LTspice to SVG converter package.

Public API
----------
The package exposes a high-level programmatic interface via :mod:`src.library`:

.. code-block:: python

    from src.library import convert, convert_to_string

    # Save SVG to disk (returns Path to written file)
    svg_path = convert("schematic.asc")

    # Get SVG content as a string without writing to disk
    svg_str = convert_to_string("schematic.asc")

See :mod:`src.library` for full parameter documentation.
"""

from src.library import convert, convert_to_string

__all__ = ["convert", "convert_to_string"]
