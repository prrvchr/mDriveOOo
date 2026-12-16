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

from ..unotool.helper import getStringResource

from ..config.configuration import State

from ..config.configuration import g_resource

from ..configuration import g_extension
from ..configuration import g_identifier

from dataclasses import astuple
from dataclasses import dataclass
from dataclasses import InitVar
from typing import Optional


@dataclass
class SetupState:
    extension: bool = True
    jcode: int = 0
    database: bool = True
    pcode: int = 0
    state: InitVar[bool] = True

    def __post_init__(self, state: bool):
        if not state:
            self.extension = False
            self.jcode = 6
            self.database = False
            self.pcode = 2

    def toTuple(self) -> tuple:
        return astuple(self)

    @property
    def java(self) -> bool:
        return self.jcode == 0

    @property
    def python(self) -> bool:
        return self.pcode == 0

    @property
    def fallback(self) -> bool:
        return State.fallback

    @property
    def restart(self) -> bool:
        return State.restart

    @property
    def valid(self) -> bool:
        return all([self.extension, self.java, self.python])

    @property
    def runnable(self) -> bool:
        return self.valid and not self.restart

    @property
    def code(self) -> int:
        if not self.extension:
            return 1
        if not self.java:
            return 1 + self.jcode
        if not self.database:
            return 8
        if self.fallback and not self.restart:
            return State.FALLBACK
        if not self.python:
            return 9 + self.pcode
        if self.restart:
            return State.RESTART
        return State.OK

    def getMessageUrl(self, ctx, code: Optional[int] = None):
        resolver = self._getResolver(ctx)
        msg = self._resolveString(resolver, 10101, code).format(extension=g_extension)
        url = self._resolveString(resolver, 20101, code).format(extension=g_extension)
        return msg, url

    def getMessage(self, ctx, code: Optional[int] = None) -> str:
        return self._resolveString(self._getResolver(ctx), 10101, code).format(extension=g_extension)

    def getUrl(self, ctx, code: Optional[int] = None) -> str:
        return self._resolveString(self._getResolver(ctx), 20101, code).format(extension=g_extension)

    def _getResolver(self, ctx):
        return getStringResource(ctx, g_identifier, g_resource, 'SetupState')

    def _resolveString(self, resolver, base, code):
        resource = base + self.code if code is None else base + code
        return resolver.resolveString(resource)
