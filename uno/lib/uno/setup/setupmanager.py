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

from com.sun.star.lang import XServiceInfo

from com.sun.star.task import XAsyncJob

from .dialog.setupmanager import SetupManager as Manager

from ..unotool.helper import findFrame
from ..unotool.helper import getJobArguments
from ..unotool.helper import notifyDispatch

import traceback


class SetupManager(unohelper.Base,
                   XServiceInfo,
                   XAsyncJob):
    _implementation_name = ''
    _service_names = ()
    _setup_name = ''

    def __init__(self, ctx):
        self._ctx = ctx

    # XAsyncJob
    def executeAsync(self, arguments, listener):
        try:
            kwargs = getJobArguments(arguments)
            frame = findFrame(self._ctx, self._setup_name)
            if frame:
                frame.getContainerWindow().toFront()
                notifyDispatch(self, kwargs.get('dispatch'))
            else:
                Manager(self._ctx, self, name=self._setup_name, **self._getSetupKwargs(), **kwargs)
        except Exception:
            # FIXME: It is essential to notify LibreOffice of
            # FIXME: the Job's completion so as not to block its loading.
            print("SetupService.executeAsync() ERROR: %s" % traceback.format_exc())
        finally:
            if listener is not None:
                listener.jobFinished(self, None)
        return None

    def _getSetupKwargs(self):
        return {}

    # XServiceInfo
    def supportsService(self, service):
        return service in self._service_names

    def getImplementationName(self):
        return self._implementation_name

    def getSupportedServiceNames(self):
        return self._service_names
