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

import uno

from com.sun.star.ucb.ContentAction import INSERTED
from com.sun.star.ucb.ContentAction import DELETED
from com.sun.star.ucb.ContentAction import EXCHANGED

from com.sun.star.ucb import InteractiveAugmentedIOException

from com.sun.star.sdb import ParametersRequest

from .unotool.helper import createMessageBox
from .unotool.helper import executeDesktopDispatch
from .unotool.helper import getProperty
from .unotool.helper import getPropertyValue
from .unotool.helper import parseUrl

from .oauth20.configuration import g_identifier as g_identifier1
from .oauth20.configuration import g_extension as g_extension1
from .oauth20.configuration import g_version as g_version1

from .jdbcdriver.configuration import g_identifier as g_identifier2
from .jdbcdriver.configuration import g_extension as g_extension2
from .jdbcdriver.configuration import g_version as g_version2

from .configuration import g_identifier


def getExtensions():
    return {g_identifier1: (g_extension1, g_version1),
            g_identifier2: (g_extension2, g_version2)}


def startReplication(ctx, listener=None, /, **kwargs):  # noqa
    print("helper.startReplication() 1")
    url = f'vnd.sun.star.job:service={g_identifier}.Replicator'
    executeDesktopDispatch(ctx, url, listener, **kwargs)
    print("helper.startReplication() 2")


def getPresentationUrl(transformer, url):
    # FIXME: Sometimes the url can end with a dot, it must be removed
    url = url.rstrip('.')
    uri = parseUrl(transformer, url)
    if uri is not None:
        url = transformer.getPresentation(uri, True)
    return url


def propertyChange(source, name, oldvalue, newvalue):
    if name in source.propertiesListener:
        events = (_getPropertyChangeEvent(source, name, oldvalue, newvalue), )
        for listener in source.propertiesListener[name]:
            listener.propertiesChange(events)


def setContentData(content, call, properties, index=1):
    row = _getContentProperties(content, properties)
    for i, name in enumerate(properties, 1):
        value = row.getObject(i, None)
        print ("items._setContentData(): name:%s - value:%s" % (name, value))
        if value is None:
            continue
        if name in ('Name', 'MimeType'):
            call.setString(index, value)
        elif name in ('DateCreated', 'DateModified'):
            call.setTimestamp(index, value)
        elif name in ('Trashed', 'CanAddChild', 'CanRename', 'IsReadOnly', 'IsVersionable'):
            call.setBoolean(index, value)
        elif name in ('Size', 'ConnectionMode'):
            call.setLong(index, value)
        index += 1
    return index


def getPump(ctx):
    return ctx.ServiceManager.createInstance('com.sun.star.io.Pump')


def getPipe(ctx):
    return ctx.ServiceManager.createInstance('com.sun.star.io.Pipe')


def getContentEvent(source, action, content, identifier):
    event = uno.createUnoStruct('com.sun.star.ucb.ContentEvent')
    event.Source = source
    event.Action = action
    event.Content = content
    event.Id = identifier
    return event


def getCommand(name, argument, handle=-1):
    command = uno.createUnoStruct('com.sun.star.ucb.Command')
    command.Name = name
    command.Handle = handle
    command.Argument = argument
    return command


def getCommandInfo(name, typename='', handle=-1):
    command = uno.createUnoStruct('com.sun.star.ucb.CommandInfo')
    command.Name = name
    if typename:
        command.ArgType = uno.getTypeByName(typename)
    command.Handle = handle
    return command


def getContentInfo(ctype, attributes=0, properties=()):
    info = uno.createUnoStruct('com.sun.star.ucb.ContentInfo')
    info.Type = ctype
    info.Attributes = attributes
    info.Properties = properties
    return info


def getMimeType(ctx, stream):
    mimetype = 'application/octet-stream'
    detection = ctx.ServiceManager.createInstance('com.sun.star.document.TypeDetection')
    descriptor = (getPropertyValue('InputStream', stream), )
    mtype, _ = detection.queryTypeByDescriptor(descriptor, True)
    if detection.hasByName(mtype):
        properties = detection.getByName(mtype)
        for prop in properties:
            if prop.Name == "MediaType":
                mimetype = prop.Value
    return mimetype


def getParametersRequest(source, connection, message):
    r = ParametersRequest()
    r.Message = message
    r.Context = source
    r.Classification = uno.Enum('com.sun.star.task.InteractionClassification', 'QUERY')
    r.Connection = connection
    return r


def getInteractiveAugmentedIOException(message, source, classification, code, arguments):
    e = InteractiveAugmentedIOException()
    e.Message = message
    e.Context = source
    e.Classification = uno.Enum('com.sun.star.task.InteractionClassification', classification)
    e.Code = uno.Enum('com.sun.star.ucb.IOErrorCode', code)
    e.Arguments = arguments
    return e


def notifyContentListener(_ctx, content, action, identifier=None):
    if action == INSERTED:
        identifier = content.getIdentifier()
        parent = identifier.getParent()
        parent.notify(getContentEvent(action, content, identifier))
    elif action == DELETED:
        identifier = content.getIdentifier()
        content.notify(getContentEvent(action, content, identifier))
    elif action == EXCHANGED:
        content.notify(getContentEvent(action, content, identifier))


def executeContentCommand(content, name, argument, environment):
    command = getCommand(name, argument)
    return content.execute(command, 0, environment)


def getExceptionMessage(logger, code, extension, *args):
    title = logger.resolveString(code, extension)
    message = logger.resolveString(code + 1, *args)
    return title, message


def showWarning(ctx, title, message):
    msgbox = createMessageBox(ctx, title, message)
    msgbox.execute()
    msgbox.dispose()


# Private method
def _getContentProperties(content, properties):
    namedvalues = []
    for name in properties:
        namedvalues.append(getProperty(name))
    command = getCommand('getPropertyValues', tuple(namedvalues))
    return content.execute(command, 0, None)


def _getPropertyChangeEvent(source, name, oldvalue, newvalue, further=False, handle=-1):
    event = uno.createUnoStruct('com.sun.star.beans.PropertyChangeEvent')
    event.Source = source
    event.PropertyName = name
    event.Further = further
    event.PropertyHandle = handle
    event.OldValue = oldvalue
    event.NewValue = newvalue
    return event
