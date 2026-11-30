# -*- coding: utf-8 -*-
"""QGIS Plugin entry point for Batch Clip Reproject & Buffer."""


def classFactory(iface):
    """Load BatchToolsPlugin class from plugin.py."""
    from .plugin import BatchToolsPlugin
    return BatchToolsPlugin(iface)
