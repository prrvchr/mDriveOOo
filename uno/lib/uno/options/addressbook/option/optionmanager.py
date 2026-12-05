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

from com.sun.star.logging.LogLevel import INFO

from .optionmodel import OptionModel

from .optionview import OptionView

from .optionhandler import OptionHandler

from ..logger.logmanager import LogManager

from ...unotool.helper import createService
from ...unotool.helper import getDesktop

from ...configuration import g_implementation
from ...configuration import g_protocol


class OptionManager():
    def __init__(self, ctx, window, config, logger):
        self._ctx = ctx
        self._model = OptionModel(ctx, config)
        self._view = OptionView(ctx, window, OptionHandler(self), self._model.getViewData())
        self._logmanager = LogManager(ctx, self._view.getFrame())
        self._logger = logger
        self._logger.logprb(INFO, 'OptionManager', '__init__()', 301)
        self._model.loadDriver()

    def getLayout(self):
        return self._view.getLayout().addLayout(self._logmanager.getLayout())

    def getDataSourceUrl(self):
        return self._model.getDataSourceUrl()

    def init(self, state):
        self._logmanager.init()
        self._view.initView(*self._model.getInitData(state))
        self._logger.logprb(INFO, 'OptionManager', 'init()', 311)
        self._checkDriver()

    def refresh(self, state):
        self._view.refreshView(state)
        self._checkDriver()

    def dispose(self):
        self._logmanager.dispose()
        self._view.dispose()

    def saveSetting(self):
        option = self._model.setViewData(*self._view.getViewData())
        saved = self._logmanager.saveSetting()
        self._logger.logprb(INFO, 'OptionManager', 'saveSetting()', 321, option, saved)
        return saved

    def viewData(self):
        getDesktop(self._ctx).loadComponentFromURL(self.getDataSourceUrl(), '_default', 0, ())

    def _checkDriver(self):
        createService(self._ctx, g_implementation).getPropertyInfo(g_protocol, ())
