#!
# -*- coding: utf-8 -*-

"""
╔════════════════════════════════════════════════════════════════════════════════════╗
║                                                                                    ║
║   Copyright (c) 2020-25 https://prrvchr.github.io                                  ║
║                                                                                    ║
║   Permission is hereby granted, free of charge, to any person obtaining            ║
║   a copy of this software and associated documentation files (the "Software"),     ║
║   to deal in the Software without restriction, including without limitation        ║
║   the rights to use, copy, modify, merge, publish, distribute, sublicense,         ║
║   and/or sell copies of the Software, and to permit persons to whom the Software   ║
║   is furnished to do so, subject to the following conditions:                      ║
║                                                                                    ║
║   The above copyright notice and this permission notice shall be included in       ║
║   all copies or substantial portions of the Software.                              ║
║                                                                                    ║
║   THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,                  ║
║   EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES                  ║
║   OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.        ║
║   IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY             ║
║   CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,             ║
║   TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE       ║
║   OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.                                    ║
║                                                                                    ║
╚════════════════════════════════════════════════════════════════════════════════════╝
"""

from ...unotool.helper import canUpdatePackages
from ...unotool.helper import getStringResource

from ...config.configuration import g_dialog

from ...configuration import g_extension
from ...configuration import g_identifier


class SetupModel():
    def __init__(self, ctx, config):
        self._config = config
        self._update = canUpdatePackages()
        self._resolver = getStringResource(ctx, g_identifier, g_dialog, 'SetupOption')
        self._resources = {'Title': 'SetupOption.FixedLine1.Label'}

    @property
    def _setup(self):
        return self._config.getByHierarchicalName('Setup/Update')

    @_setup.setter
    def _setup(self, setup):
        self._config.getByName('Setup').replaceByName('Update', setup)

# OptionsModel getter methods
    def getViewData(self):
        return self._getTitle()

    def getInitData(self):
        return self._setup, self._update

# OptionsModel setter methods
    def saveSetting(self, setup):
        if self._update and setup != self._setup:
            self._setup = setup
            return True
        return False

# OptionsModel private getter methods
    def _getTitle(self):
        resource = self._resources.get('Title')
        return self._resolver.resolveString(resource).format(extension=g_extension)
