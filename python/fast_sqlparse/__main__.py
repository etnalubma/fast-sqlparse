#!/usr/bin/env python
#
# Copyright (C) 2009-2020 the sqlparse authors and contributors
# <see AUTHORS file>
#
# This module is part of python-sqlparse and is released under
# the BSD License: https://opensource.org/licenses/BSD-3-Clause

"""Entry point for ``python -m fast_sqlparse``."""

import sys

from .cli import main

if __name__ == '__main__':
    sys.exit(main())
