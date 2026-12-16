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

import unohelper

from com.sun.star.awt import XCallback

from .setupstate import SetupState

from ..unotool.helper import getCallBack
from ..unotool.helper import getResourceLocation
from ..unotool.helper import getSimpleFile
from ..unotool.helper import getStringResource

from .task.helper import checkAgent
from .task.helper import checkExtension
from .task.helper import checkPython
from .task.helper import getJavaStatus
from .task.helper import getJavaVersion
from .task.helper import getRequirementsUrl
from .task.helper import getSetupUpdateMode

from ..config.configuration import g_resource

from ..configuration import g_identifier

from threading import Timer


class Check():
    def __init__(self, ctx, *, database=None, java=None, agent=None, python=False, extensions=None, mode=None):
        self._state = SetupState()
        self._steps = self._getCheckStep(ctx, database, java, agent, python, extensions, mode)

    def stepCheckExtension(self, ctx, identifier, name, version):
        self._state.extension &= checkExtension(ctx, identifier, name, version)

    def stepCheckJavaStatus(self, ctx):
        self._state.jcode = getJavaStatus(ctx)

    def stepCheckJavaVersion(self, ctx, extension, version, script):
        self._state.jcode, _ = getJavaVersion(ctx, extension, version, script)

    def stepCheckJavaAgent(self, ctx, service, url, agent):
        self._state.jcode = checkAgent(ctx, service, url, agent)

    def stepCheckDataBase(self, ctx, database):
        self._state.database = getSimpleFile(ctx).exists(database)

    def stepCheckPython(self, ctx, mode):
        self._state.pcode = 2
        url = getResourceLocation(ctx, g_identifier)
        requirements = getRequirementsUrl(url)
        if getSimpleFile(ctx).exists(requirements):
            if mode is None:
                mode = getSetupUpdateMode(ctx, g_identifier)
            self._state.pcode = checkPython(url, requirements, mode)

    def _getCheckStep(self, ctx, database, java, agent, python, extensions, mode):
        if extensions:
            for identifier, infos in extensions.items():
                yield self._getStepCheckExtension(ctx, identifier, *infos)
        if java:
            yield self._getStepCheckJavaStatus(ctx)
            if self._state.java:
                yield self._getStepCheckJavaVersion(ctx, *java)
            if self._state.java and agent:
                yield self._getStepCheckJavaAgent(ctx, *agent)
        if database:
            yield self._getStepCheckDataBase(ctx, database)
        if python:
            yield self._getStepCheckPython(ctx, mode)

    def _getStepCheckExtension(self, ctx, identifier, name, version):
        return 10201, (name, version), self.stepCheckExtension, ctx, identifier, name, version

    def _getStepCheckJavaStatus(self, ctx):
        return 10301, (), self.stepCheckJavaStatus, ctx

    def _getStepCheckJavaVersion(self, ctx, extension, version, script):
        return 10401, (version, ), self.stepCheckJavaVersion, ctx, extension, version, script

    def _getStepCheckJavaAgent(self, ctx, service, url, agent):
        return 10501, (), self.stepCheckJavaAgent, ctx, service, url, agent

    def _getStepCheckDataBase(self, ctx, database):
        return 10601, (database, ), self.stepCheckDataBase, ctx, database

    def _getStepCheckPython(self, ctx, mode):
        return 10701, (), self.stepCheckPython, ctx, mode

    @classmethod
    def getState(cls, ctx, *, database=None, java=None, agent=None, python=False, extensions=None, mode=None) -> SetupState:
        checker = cls(ctx, database=database, java=java, agent=agent, python=python, extensions=extensions, mode=mode)
        try:
            for _resource, _args, call, *args in checker._steps:
                call(*args)
                if not checker._state.valid:
                    break
        except Exception:
            import traceback
            traceback.print_exc()
            return SetupState(state=False)
        return checker._state

    @classmethod
    def isValid(cls, ctx, *, database=None, java=None, agent=None, python=False, extensions=None, mode=None) -> bool:
        return cls.getState(ctx, database=database, java=java, agent=agent, python=python, extensions=extensions, mode=mode).valid

    @classmethod
    def isRunnable(cls, ctx, *, database=None, java=None, agent=None, python=False, extensions=None, mode=None) -> bool:
        return cls.getState(ctx, database=database, java=java, agent=agent, python=python, extensions=extensions, mode=mode).runnable


class SetupCheck(unohelper.Base,
                 XCallback,
                 Check):
    def __init__(self, ctx, callback, /, database=None, java=None, agent=None, python=False, extensions=None, mode=None, progress=None, **kwargs):  # noqa
        Check.__init__(self, ctx, database=database, java=java, agent=agent, python=python, extensions=extensions, mode=mode)
        self._delai = 0.05
        self._callback = callback
        self._progress = progress
        self._kwargs = kwargs
        self._resolver = getStringResource(ctx, g_identifier, g_resource, 'SetupCheck') if progress else None
        self._asyncCall = getCallBack(ctx)
        self._timer = None
        self._cancelled = False
        self._step = 0
        self._total = len(extensions) if extensions else 0
        self._total += sum(1 for x in (database, java, java, java and agent, python) if x)

    def start(self):
        self._schedule(0.01)

    def cancel(self):
        self._cancelled = True
        self._progress = None
        self._callback = None
        self._asyncCall = None
        if self._timer:
            self._timer.cancel()
            self._timer = None

    # XCallback (always executed on the VCL UI thread)
    def notify(self, data):
        if self._cancelled:
            return
        action, payload = data
        if action == 'start':
            if self._progress:
                self._progress.start(self._resolver.resolveString(10101), self._total)
        elif action == 'step':
            if self._progress:
                step, resource, args = payload
                self._progress.setText(self._resolver.resolveString(resource) % args)
                self._progress.setValue(step)
        elif action == 'done':
            if self._callback:
                self._callback(self._state, **self._kwargs)

    # Execution of steps on a worker thread (never on the VCL thread)
    def _run(self):
        try:
            if self._cancelled:
                return
            if self._progress and self._step == 0:
                self._call(('start', None))

            resource, args, call, *kwargs = next(self._steps)
            call(*kwargs)

            if self._cancelled:
                return
            self._step += 1
            if self._progress:
                self._call(('step', (self._step, resource, args)))
            self._schedule(self._delai)

        except StopIteration:
            self._call(('done', None))

        except Exception:
            self._state = SetupState(state=False)
            self._call(('done', None))

    def _schedule(self, delay):
        if not self._cancelled:
            self._timer = Timer(delay, self._run)
            self._timer.daemon = True
            self._timer.start()

    def _call(self, data):
        call = self._asyncCall
        if not self._cancelled and call is not None:
            call.addCallback(self, data)
