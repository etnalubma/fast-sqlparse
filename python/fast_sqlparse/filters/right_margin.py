#
# Copyright (C) 2009-2020 the sqlparse authors and contributors
# <see AUTHORS file>
#
# This module is part of python-sqlparse and is released under
# the BSD License: https://opensource.org/licenses/BSD-3-Clause

"""Compatibility filter for the reference's unfinished right-margin option."""


class RightMarginFilter:
    def __init__(self, width=79):
        self.width = width
        self.line = ''

    def process(self, statement):
        raise NotImplementedError
