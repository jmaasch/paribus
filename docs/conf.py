"""Sphinx configuration for the paribus project site."""

import os
from importlib.metadata import version as package_version

project = "paribus"
release = package_version("paribus")
version = release
html_title = "paribus"
html_baseurl = "https://jmaasch.github.io/paribus/"
html_theme = "furo"
html_static_path = ["_static"]
html_css_files = ["paribus.css"]
templates_path = ["_templates"]
html_show_sourcelink = False

extensions = [
    "myst_nb",
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",
    "sphinx.ext.napoleon",
    "sphinx.ext.intersphinx",
    "sphinx_copybutton",
]

intersphinx_mapping = {
    "python": ("https://docs.python.org/3/", None),
    "networkx": ("https://networkx.org/documentation/stable/", None),
    "pandas": ("https://pandas.pydata.org/docs/", None),
}
autosummary_generate = True
nitpicky = True
exclude_patterns = ["_build", "**/.ipynb_checkpoints"]
myst_enable_extensions = ["colon_fence", "dollarmath"]
nb_execution_mode = os.environ.get("PARIBUS_NOTEBOOK_EXECUTION", "force")
nb_execution_raise_on_error = True
nb_execution_timeout = 90

html_theme_options = {
    "light_css_variables": {
        "color-background-primary": "#fffdf5",
        "color-background-secondary": "#f7f3e6",
        "color-foreground-primary": "#202822",
        "color-foreground-secondary": "#48564d",
        "color-brand-primary": "#23594d",
        "color-brand-content": "#23594d",
        "font-stack": "system-ui, sans-serif",
        "font-stack--monospace": "ui-monospace, Consolas, monospace",
    },
    "dark_css_variables": {
        "color-background-primary": "#1c2420",
        "color-background-secondary": "#222d27",
        "color-foreground-primary": "#f1eee0",
        "color-brand-primary": "#a9d7c5",
        "color-brand-content": "#a9d7c5",
    },
}
