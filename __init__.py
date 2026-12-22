# -*- coding: utf-8 -*-
"""ComfyUI-Sapiens2Pose - rewrite the 308-keypoint pose output of Sapiens2-Pose into OpenPose style pose nodes"""

try:
    from .nodes import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS
except ImportError:      # a few loaders treat this folder as a top-level module
    from nodes import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
