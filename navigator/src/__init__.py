# SPDX-License-Identifier: GPL-3.0-or-later
"""Kölner Dom Navigator. Entry points for a Blender 5.2 extension."""

def register():
    from . import panel
    panel.register()

def unregister():
    from . import panel
    panel.unregister()
