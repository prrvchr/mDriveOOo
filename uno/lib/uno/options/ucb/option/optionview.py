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

from ...unotool.layout import Layout

from ...unotool.linklistener import LinkListener

from ...unotool.sublayout import SubLayout

from ...unotool.helper import getContainerWindow

from ...configuration import g_identifier

import traceback


class OptionView():
    def __init__(self, ctx, window, handler, title, url, hasfile, resumable):
        self._window = getContainerWindow(ctx, window.getPeer(), handler, g_identifier, 'OptionDialog')
        self._getTitle().Model.Label = title
        self._getFile().Model.Enabled = hasfile
        self._getUpload().Model.Enabled = resumable
        self._link = LinkListener(ctx, self._getLabel())
        self._link.setUrl(url)
        self._layout = SubLayout(Layout(self._window, **self._getLayouts()))
        self._window.setVisible(True)

# OptionsView getter methods
    def getLayout(self):
        return self._layout

    def getFrame(self):
        return self._getFrame()

    def getViewData(self):
        reset = self._getResetSync().State
        reset += self._getResetFile().State
        share = bool(self._getShare().State)
        name = self._getShareName().Text
        index = self._getOptionIndex()
        timeout = int(self._getTimeout().Value)
        download = self._getSetting(0)
        upload = self._getSetting(1)
        macro = bool(self._getMacro().State)
        return reset, share, name, index, timeout, download, upload, macro

    def getChunk(self, index):
        return int(self._getChunk(index).Value)

# OptionView setter methods
    def dispose(self):
        if self._layout:
            self._layout.dispose()
            self._layout = None
        if self._link:
            self._link.dispose()
            self._link = None

    def initView(self, reset, support, share, name, index, timeout, download, upload, macro, state):
        try:
            self._getResetSync().State = int(reset != 0)
            self._getResetFile().State = int(reset == 2)
            self.enableResetFile(reset != 0)
            if support:
                self._getShare().State = int(share)
                self._getShare().Model.Enabled = True
                self._getShareName().Text = name
                self.enableShare(share)
            else:
                self._getShare().State = 0
                self._getShare().Model.Enabled = False
                self._getShareName().Text = name
                self.enableShare(False)
            self._getOption(index).State = 1
            self.enableSync(index != 3, state)
            self._getTimeout().Value = timeout
            self._setSetting(download, 0)
            self._setSetting(upload, 1)
            self._getMacro().State = int(macro)
            self.enableCustomize(macro)
            self.refreshView(state)
        except Exception:
            print("OptionView.initView() ERROR: %s" % traceback.format_exc())

    def refreshView(self, state):
        exist = state.java and state.database
        self._getResetSync().Model.Enabled = exist
        self._getResetFile().Model.Enabled = exist
        self._getDatasource().Model.Enabled = exist

    def setStep(self, step):
        self._window.Model.Step = step

    def enableShare(self, enabled):
        self._getShareName().Model.Enabled = enabled

    def enableSync(self, enabled, state):
        exist = state.java and state.database
        self._getResetSync().Model.Enabled = enabled and exist
        self._getTimeoutLabel().Model.Enabled = enabled
        self._getTimeout().Model.Enabled = enabled
        self._enableUpload(enabled)

    def enableResetFile(self, enabled):
        self._getResetFile().Model.Enabled = enabled
        if not enabled:
            self._getResetFile().State = 0

    def enableCustomize(self, enabled):
        self._getLabel().Model.Enabled = enabled
        self._getCustomize().Model.Enabled = enabled

    def setChunk(self, index, chunk):
        control = self._getChunk(index)
        control.Value = chunk
        self._getSpinUp(index).Model.Enabled = chunk < control.Max
        enabled = chunk > control.Min
        self._getSpinDown(index).Model.Enabled = enabled
        if not enabled:
            self._getSpinUp(index).setFocus()

# OptionsView private getter methods
    def _getOptionIndex(self):
        for index in range(1, 4):
            if self._getOption(index).State:
                return index

    def _getSetting(self, index):
        return {'Chunk': int(self._getChunk(index).Value),
                'Delay': int(self._getDelay(index).Value),
                'Retry': int(self._getRetry(index).Value)}

# OptionsView private setter methods
    def _disableShare(self):
        self._getShare().Model.Enabled = False
        self._getShareName().Model.Enabled = False

    def _setSetting(self, setting, index):
        self.setChunk(index, setting.get('Chunk'))
        self._getDelay(index).Value = setting.get('Delay')
        self._getRetry(index).Value = setting.get('Retry')

    def _enableUpload(self, enabled):
        control = self._getUpload()
        if not enabled and control.State:
            self._getDownload().State = 1
            self.setStep(1)
        control.Model.Enabled = enabled

    def _getLayouts(self):
        return {'horizontals': self._getHorizontals(),
                'rows': self._getRows(),
                'links': self._getLinks(),
                'tops': self._getTops()}

    def _getHorizontals(self):
        yield self._getFrame()
        yield self._getTitle()
        yield self._getShareName()

    def _getRows(self):
        yield self._getOption(2), self._getOption(3)
        yield self._getResetFile(), self._getTimeoutLabel()
        yield self._getLabel(), self._getCustomize()
        yield tuple(self._getLabels(index) for index in range(6, 8))
        yield self._getDownload(), self._getUpload()

    def _getLinks(self):
        yield (self._getNumericField(1), self._getLabels(3))
        for index in range(4, 6):
            yield (self._getNumericField(index), self._getLabels(6))
        for index in range(6, 8):
            yield (self._getNumericField(index), self._getLabels(7))

    def _getTops(self):
        yield self._getButtons(2)

# OptionsView private control methods
    def _getFrame(self):
        return self._window.getControl('FrameControl1')

    def _getTitle(self):
        return self._window.getControl('FixedLine1')

    def _getResetSync(self):
        return self._window.getControl('CheckBox1')

    def _getResetFile(self):
        return self._window.getControl('CheckBox2')

    def _getShare(self):
        return self._window.getControl('CheckBox3')

    def _getShareName(self):
        return self._window.getControl('TextField1')

    def _getOption(self, index):
        return self._window.getControl('OptionButton%s' % index)

    def _getTimeoutLabel(self):
        return self._window.getControl('Label3')

    def _getTimeout(self):
        return self._window.getControl('NumericField1')

    def _getDatasource(self):
        return self._window.getControl('CommandButton1')

    def _getFile(self):
        return self._window.getControl('CommandButton2')

    def _getSpinUp(self, index):
        index += 3
        return self._window.getControl('CommandButton%s' % index)

    def _getSpinDown(self, index):
        index += 5
        return self._window.getControl('CommandButton%s' % index)

    def _getButtons(self, index):
        return self._window.getControl('CommandButton%s' % index)

    def _getDownload(self):
        return self._window.getControl('OptionButton4')

    def _getUpload(self):
        return self._window.getControl('OptionButton5')

    def _getChunk(self, index):
        index += 2
        return self._window.getControl('NumericField%s' % index)

    def _getDelay(self, index):
        index += 4
        return self._window.getControl('NumericField%s' % index)

    def _getRetry(self, index):
        index += 6
        return self._window.getControl('NumericField%s' % index)

    def _getNumericField(self, index):
        return self._window.getControl('NumericField%s' % index)

    def _getMacro(self):
        return self._window.getControl('CheckBox4')

    def _getCustomize(self):
        return self._window.getControl('CommandButton7')

    def _getLabel(self):
        return self._window.getControl('Label8')

    def _getLabels(self, index):
        return self._window.getControl(f'Label{index}')
