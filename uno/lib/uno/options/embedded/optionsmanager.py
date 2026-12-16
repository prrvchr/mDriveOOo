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

from .optionsmodel import OptionsModel

from .optionsview import OptionsView

from .optionshandler import OptionsListener

from .option.optionmanager import OptionManager

from .setup.setuphandler import SetupHandler

from .setup.setupmanager import SetupManager

from ..config.restart import Restart

from ..runner.listener import DispatchListener

from ..setup.setupcheck import SetupCheck

from ..setup.setupjob import SetupJob

from ..setup.setupstate import SetupState

from ..editor.helper import showEditor

from ..setup.helper import getRequirementsUrl
from ..setup.helper import showSetup

from ..setup.task.helper import validateRequirements

from ..helper import getExtensions

from ..jdbcdriver.configuration import g_agent
from ..jdbcdriver.configuration import g_java
from ..jdbcdriver.configuration import g_protocol
from ..jdbcdriver.configuration import g_script
from ..jdbcdriver.configuration import g_service

from ..configuration import g_extension


class OptionsManager():
    def __init__(self, ctx, window, logger, url=None):
        self._ctx = ctx
        self._logger = logger
        self._state = None
        self._checker = None
        self._disposed = False
        self._java = g_extension, g_java, g_script
        self._agent = g_service, g_protocol, g_agent
        self._extensions = getExtensions()
        self._model = OptionsModel(ctx, url)
        self._view = OptionsView(ctx, window)
        self._restart = Restart(self.onRestartChanged)
        self._manager = OptionManager(ctx, self._view.getFrame(), self._restart, self._model.getConfig())
        self._setup = SetupManager(ctx, self._view.getSetup(), SetupHandler(self), self._model.getConfig())
        self._listener = OptionsListener(self)
        window.addEventListener(self._listener)
        SetupJob.addObserver(self.onSetupClosed)
        self._view.getLayout().addLayout(self._manager.getLayout()).addLayout(self._setup.getLayout())
        self._loadView(self.init)
        self._logger.logr(INFO, 40101)

# OptionsManager callback methods
    def init(self, state):
        self._checker = None
        if self._disposed:
            return
        self._state = state
        self._setup.init()
        self._manager.init(state)
        self._view.refreshView(*self._model.getRefreshData(state, self._restart.needed))
        if state.java:
            version = self._model.getDriverVersion(self._logger, self._getConfigApiLevel())
            self._view.setDriverVersion(version)
        self._logger.logr(INFO, 40201)

    def refresh(self, state):
        self._checker = None
        if self._disposed:
            return
        self._state = state
        self._manager.refresh(state)
        self._view.refreshView(*self._model.getRefreshData(state, self._restart.needed))

    def onRestartChanged(self, needed: bool):
        if self._disposed or self._state is None:
            return
        self._view.refreshView(*self._model.getRefreshData(self._state, needed))

    def onSetupClosed(self, state=None):
        if self._disposed:
            return
        if state:
            self.refresh(state)
        else:
            self._loadView(self.refresh)

    def dispatchFinished(self, notification):
        if self._disposed:
            return
        if notification.Result:
            self.refresh(SetupState(*notification.Result))
        else:
            self._loadView(self.refresh)

    def dispose(self, window):
        if self._disposed:
            return
        self._disposed = True
        SetupJob.removeObserver(self.onSetupClosed)
        self._restart.dispose()
        self._manager.dispose()
        self._setup.dispose()
        self._view.dispose()
        window.removeEventListener(self._listener)

# OptionsManager setter methods
    def showSetup(self):
        mode = self._setup.getSetupMode()
        showSetup(self._ctx, Dispatch=DispatchListener(self), Mode=mode)

    def showEditor(self):
        showEditor(self._ctx, validator=validateRequirements, Url=getRequirementsUrl(self._ctx))

# OptionsManager methods called by OptionsHandler
    def loadSetting(self):
        self._restart.reset()
        self._loadView(self.init)

    def saveSetting(self):
        if self._checker:
            self._checker.cancel()
        changed = self._setup.saveSetting()
        changed |= self._manager.saveSetting()
        self._restart.commit()
        self._logger.logr(INFO, 40301 + int(changed))

# OptionsManager private getter methods
    def _getConfigApiLevel(self):
        return self._manager.getConfigApiLevel()

# OptionsManager private setter methods
    def _loadView(self, callback):
        if self._disposed:
            return
        if self._checker:
            self._checker.cancel()
        mode = self._setup.getSetupMode()
        self._checker = SetupCheck(self._ctx, callback, java=self._java, agent=self._agent, python=True, extensions=self._extensions, mode=mode)
        self._checker.start()
