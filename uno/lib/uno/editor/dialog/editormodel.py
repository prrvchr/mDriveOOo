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

from ...unotool.helper import createService
from ...unotool.helper import getConfiguration
from ...unotool.helper import getFileContent
from ...unotool.helper import getLastNamedParts
from ...unotool.helper import getSimpleFile
from ...unotool.helper import getStringResource
from ...unotool.helper import getWindowPosSizes
from ...unotool.helper import isFileWritable
from ...unotool.helper import saveWindowPosSizes

from ...config.configuration import g_dialog
from ...config.configuration import g_sep

from ...configuration import g_extension
from ...configuration import g_identifier


class EditorModel():
    def __init__(self, ctx, url, validator):
        self._ctx = ctx
        self.url = url
        _path, name = getLastNamedParts(url, g_sep)
        self._name = name
        self._validator = validator
        self._possize = 'EditorPosSize'
        self._sf = getSimpleFile(ctx)
        self._content = ''
        self._writable = isFileWritable(self._sf, url)
        self._config = getConfiguration(ctx, g_identifier, True)
        self._resolver = getStringResource(ctx, g_identifier, g_dialog, 'EditorWindow')
        self._resources = {'Title': 'EditorWindow.Title',
                           'Header': 'EditorWindow.Label1.Label.%s'}

    def getViewData(self):
        return self._getWindowPosSize(), self._getTitle()

    def getFileContent(self):
        self._content = getFileContent(self._sf, self.url) if self._sf.exists(self.url) else ''
        return self._content, self._writable

    def getMessage(self, text):
        if text != self._content:
            _, msg, _, _ = self.validate(text)
            return msg, self._writable
        return '', False

    def validate(self, text):
        if self._validator:
            return self._validator(self._ctx, text)
        return True, '', 0, 0

    def saveContent(self, text):
        output = createService(self._ctx, 'com.sun.star.io.TextOutputStream')
        stream = self._sf.openFileWrite(self.url)
        try:
            stream.truncate()
            output.setOutputStream(stream)
            output.setEncoding('UTF-8')
            output.writeString(text)
        finally:
            output.closeOutput()
        self._content = text

    def saveWindowPosSize(self, possize):
        saveWindowPosSizes(self._config, self._config.EditorPosSizes, self.url, possize, self._possize)

    def _getWindowPosSize(self):
        return getWindowPosSizes(self._config.EditorPosSizes, self.url, self._possize)

# SetupModel StringRessoure methods
    def _getTitle(self):
        resource = self._resources.get('Title')
        return self._resolver.resolveString(resource).format(extension=g_extension, filename=self._name)
