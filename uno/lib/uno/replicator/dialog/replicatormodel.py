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

from com.sun.star.awt import Rectangle

from ...unotool.helper import getConfiguration
from ...unotool.helper import getStringResource
from ...unotool.helper import saveWindowPosSize

from ...config.configuration import g_dialog

from ...configuration import g_extension
from ...configuration import g_identifier


class ReplicatorModel():
    def __init__(self, ctx):
        self._ctx = ctx
        self._config = getConfiguration(ctx, g_identifier, True)
        self._resolver = getStringResource(ctx, g_identifier, g_dialog, 'Replicator')
        self._resources = {'Title': 'Replicator.Title',
                           'Label': 'Replicator.Label1.Label.%s'}

    @property
    def _show(self):
        return self._config.getByHierarchicalName('Replicator/Show')

    @_show.setter
    def _show(self, show):
        self._config.getByName('Replicator').replaceByName('Show', show)

# ReplicatorModel getter methods
    def getViewData(self):
        return self._getDialogPosition(), self._show, self._getDialogTitle()

    def getTimeout(self):
        return self._config.getByHierarchicalName('Replicator/Timeout')

    def getLabelState(self, state):
        return self._getLabelState(state)

# ReplicatorModel setter methods
    def savePosSize(self, possize):
        saveWindowPosSize(self._config, possize, 'Replicator')

    def saveSetting(self, show):
        if show != self._show:
            self._show = show
        if self._config.hasPendingChanges():
            self._config.commitChanges()

# ReplicatorModel private getter methods
    def _getDialogPosition(self):
        return Rectangle(*self._config.getByHierarchicalName('Replicator/PosSize'))

# ReplicatorModel private setter methods
    def _getDialogTitle(self):
        resource = self._resources.get('Title')
        return self._resolver.resolveString(resource).format(extension=g_extension)

    def _getLabelState(self, state):
        resource = self._resources.get('Label') % state
        return self._resolver.resolveString(resource)
