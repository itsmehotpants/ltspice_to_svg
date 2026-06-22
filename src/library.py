"""
Python library interface for LTspice to SVG conversion.

This module provides a programmatic API for converting LTspice schematic files
(.asc) to SVG format, without requiring subprocess or command-line invocation.

Example usage::

    from src.library import convert, convert_to_string

    # Convert a schematic file to SVG and save to disk
    output_path = convert("my_schematic.asc")

    # Convert and get the SVG content as a string (no file written)
    svg_str = convert_to_string("my_schematic.asc", stroke_width=1.5)

    # Convert with custom options and a specific output path
    output_path = convert(
        "my_schematic.asc",
        output="output/my_schematic.svg",
        ltspice_lib="/path/to/LTspice/lib/sym",
        stroke_width=1.5,
        base_font_size=14.0,
        no_component_value=True,
    )
"""

import os
import platform
from pathlib import Path
from typing import Optional, Union

from src.parsers.schematic_parser import SchematicParser
from src.renderers.svg_renderer import SVGRenderer
from src.renderers.rendering_config import RenderingConfig


def _resolve_ltspice_lib(ltspice_lib: Optional[str]) -> Optional[str]:
    """Resolve the LTspice library path.

    Uses the explicitly provided path if given, falls back to the
    ``LTSPICE_LIB_PATH`` environment variable, and finally attempts to
    detect the default installation location for the current OS.

    Args:
        ltspice_lib: Explicit path to the LTspice symbol library, or
            ``None`` to use auto-detection.

    Returns:
        The resolved library path string, or ``None`` if it cannot be
        determined (non-fatal; symbol lookup will simply fail at
        render time if the path is required).
    """
    if ltspice_lib:
        return ltspice_lib

    env_path = os.environ.get("LTSPICE_LIB_PATH")
    if env_path:
        return env_path

    system = platform.system()
    username = os.getenv("USERNAME") or os.getenv("USER")
    if system == "Darwin":
        return f"/Users/{username}/Library/Application Support/LTspice/lib/sym"
    elif system == "Windows":
        return f"C:\\Users\\{username}\\AppData\\Local\\LTspice\\lib\\sym"
    return None


def _build_config(
    stroke_width: float,
    base_font_size: float,
    dot_size_multiplier: float,
    viewbox_margin: float,
    font_family: str,
    no_text: bool,
    no_schematic_comment: bool,
    no_spice_directive: bool,
    no_nested_symbol_text: bool,
    no_component_name: bool,
    no_component_value: bool,
    no_net_label: bool,
    no_pin_name: bool,
) -> tuple:
    """Build a RenderingConfig and resolved text_options dict.

    Returns:
        (RenderingConfig, text_options dict, render_text bool)
    """
    text_options = {
        "no_schematic_comment": no_schematic_comment,
        "no_spice_directive": no_spice_directive,
        "no_nested_symbol_text": no_nested_symbol_text,
        "no_component_name": no_component_name,
        "no_component_value": no_component_value,
        "no_net_label": no_net_label,
        "no_pin_name": no_pin_name,
    }
    if no_text:
        text_options = {k: True for k in text_options}

    config = RenderingConfig(
        stroke_width=stroke_width,
        base_font_size=base_font_size,
        dot_size_multiplier=dot_size_multiplier,
        viewbox_margin=viewbox_margin,
        font_family=font_family,
        **text_options,
    )
    return config, text_options, not no_text


def convert(
    asc_file: Union[str, Path],
    output: Optional[Union[str, Path]] = None,
    *,
    ltspice_lib: Optional[str] = None,
    stroke_width: float = 2.0,
    base_font_size: float = 16.0,
    dot_size_multiplier: float = 1.5,
    viewbox_margin: float = 10.0,
    font_family: str = "Arial",
    no_text: bool = False,
    no_schematic_comment: bool = False,
    no_spice_directive: bool = False,
    no_nested_symbol_text: bool = False,
    no_component_name: bool = False,
    no_component_value: bool = False,
    no_net_label: bool = False,
    no_pin_name: bool = False,
) -> Path:
    """Convert an LTspice schematic file to SVG and save it to disk.

    Args:
        asc_file: Path to the LTspice ``.asc`` schematic file.
        output: Destination path for the generated SVG file.  Defaults to
            the same directory and base name as *asc_file* with a ``.svg``
            extension.
        ltspice_lib: Path to the LTspice symbol library directory.  When
            omitted the function checks the ``LTSPICE_LIB_PATH`` environment
            variable and then falls back to the OS default location.
        stroke_width: Width of lines in the SVG output (default ``2.0``).
        base_font_size: Base font size in pixels (default ``16.0``).
        dot_size_multiplier: Size of junction dots relative to
            *stroke_width* (default ``1.5``).
        viewbox_margin: Margin around schematic elements as a percentage of
            the viewbox (default ``10.0``).
        font_family: CSS font family for text elements (default ``"Arial"``).
        no_text: Master switch - suppress *all* text elements when ``True``.
        no_schematic_comment: Suppress schematic comment text.
        no_spice_directive: Suppress SPICE directive text.
        no_nested_symbol_text: Suppress text inside nested symbols.
        no_component_name: Suppress component name labels.
        no_component_value: Suppress component value labels.
        no_net_label: Suppress net-label flag text.
        no_pin_name: Suppress I/O pin name text (pin shapes are kept).

    Returns:
        :class:`pathlib.Path` pointing to the written SVG file.

    Raises:
        FileNotFoundError: If *asc_file* does not exist.
        OSError: If the SVG file cannot be written.

    Example::

        from src.library import convert

        svg_path = convert("examples/rc_filter.asc", stroke_width=1.5)
        print(f"Saved to {svg_path}")
    """
    asc_path = Path(asc_file)
    if not asc_path.exists():
        raise FileNotFoundError(f"Schematic file not found: {asc_path}")

    svg_path = Path(output) if output else asc_path.with_suffix(".svg")

    lib_path = _resolve_ltspice_lib(ltspice_lib)
    if lib_path:
        os.environ["LTSPICE_LIB_PATH"] = lib_path

    config, text_options, render_text = _build_config(
        stroke_width, base_font_size, dot_size_multiplier, viewbox_margin,
        font_family, no_text, no_schematic_comment, no_spice_directive,
        no_nested_symbol_text, no_component_name, no_component_value,
        no_net_label, no_pin_name,
    )

    parser = SchematicParser(str(asc_path))
    data = parser.parse()

    renderer = SVGRenderer(config)
    if any(text_options.values()):
        renderer.set_text_rendering_options(**text_options)

    renderer.load_schematic(data["schematic"], data["symbols"])
    renderer.create_drawing(str(svg_path))
    renderer.render_wires(dot_size_multiplier)
    renderer.render_symbols()
    if render_text:
        renderer.render_texts()
    renderer.render_shapes()
    renderer.render_flags()
    renderer.save()

    return svg_path


def convert_to_string(
    asc_file: Union[str, Path],
    *,
    ltspice_lib: Optional[str] = None,
    stroke_width: float = 2.0,
    base_font_size: float = 16.0,
    dot_size_multiplier: float = 1.5,
    viewbox_margin: float = 10.0,
    font_family: str = "Arial",
    no_text: bool = False,
    no_schematic_comment: bool = False,
    no_spice_directive: bool = False,
    no_nested_symbol_text: bool = False,
    no_component_name: bool = False,
    no_component_value: bool = False,
    no_net_label: bool = False,
    no_pin_name: bool = False,
) -> str:
    """Convert an LTspice schematic to SVG and return the result as a string.

    This is a convenience wrapper around :func:`convert` that writes the SVG
    to a temporary file, reads it back, removes the temporary file, and
    returns the SVG content.  This is useful when the caller wants to embed
    the SVG in a web page or pass it to another tool without touching the
    filesystem permanently.

    Args:
        asc_file: Path to the LTspice ``.asc`` schematic file.
        ltspice_lib: Optional explicit LTspice symbol library path.
        stroke_width: Line width in the SVG (default ``2.0``).
        base_font_size: Base font size in pixels (default ``16.0``).
        dot_size_multiplier: Junction dot size multiplier (default ``1.5``).
        viewbox_margin: Margin as percentage of viewbox (default ``10.0``).
        font_family: CSS font family (default ``"Arial"``).
        no_text: Suppress all text when ``True``.
        no_schematic_comment: Suppress schematic comments.
        no_spice_directive: Suppress SPICE directives.
        no_nested_symbol_text: Suppress nested symbol text.
        no_component_name: Suppress component name labels.
        no_component_value: Suppress component value labels.
        no_net_label: Suppress net-label text.
        no_pin_name: Suppress pin name text.

    Returns:
        The complete SVG document as a UTF-8 string.

    Raises:
        FileNotFoundError: If *asc_file* does not exist.

    Example::

        from src.library import convert_to_string

        svg = convert_to_string("examples/rc_filter.asc")
        # Embed directly in HTML
        html = f"<html><body>{svg}</body></html>"
    """
    import tempfile

    asc_path = Path(asc_file)
    with tempfile.NamedTemporaryFile(suffix=".svg", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    try:
        convert(
            asc_path,
            output=tmp_path,
            ltspice_lib=ltspice_lib,
            stroke_width=stroke_width,
            base_font_size=base_font_size,
            dot_size_multiplier=dot_size_multiplier,
            viewbox_margin=viewbox_margin,
            font_family=font_family,
            no_text=no_text,
            no_schematic_comment=no_schematic_comment,
            no_spice_directive=no_spice_directive,
            no_nested_symbol_text=no_nested_symbol_text,
            no_component_name=no_component_name,
            no_component_value=no_component_value,
            no_net_label=no_net_label,
            no_pin_name=no_pin_name,
        )
        return tmp_path.read_text(encoding="utf-8")
    finally:
        tmp_path.unlink(missing_ok=True)
