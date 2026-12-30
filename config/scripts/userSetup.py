"""
File    : userSetup.py
Project : me-lila
Author  : Yuri Meshalkin (yuri.meshalkin@gmail.com)

Created : Friday, 25th December 2026 11:47:54 pm
Modified: Friday, 25th December 2026 11:47:54 pm

(c) Copyright 2019 - 2026 Yuri Meshalkin, MeshStudio

Description:
    Runs at every Lila startup. Makes the me_lila package importable.

"""

import sys

ME_LILA_SOURCE = "/data/code/scripts/me/me-lila/source"
if ME_LILA_SOURCE not in sys.path:
    sys.path.append(ME_LILA_SOURCE)
