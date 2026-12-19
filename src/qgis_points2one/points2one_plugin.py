# -----------------------------------------------------------
#
# Points2One
# Copyright (C) 2010-2011 Pavol Kapusta <pavol.kapusta@gmail.com>
# Copyright (C) 2011, 2013 Goyo <goyodiaz@gmail.com>
#
# -----------------------------------------------------------
#
# licensed under the terms of GNU GPL 2
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License along
# with this program; if not, write to the Free Software Foundation, Inc.,
# 51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA.
#
# ---------------------------------------------------------------------

from pathlib import Path

from qgis.core import QgsApplication, QgsSettings
from qgis.PyQt.QtCore import QCoreApplication, QLocale, QTranslator
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QAction

from qgis_points2one.about_dialog import AboutDialog
from qgis_points2one.points2one_gui import points2One


class points2one:
    def __init__(self, iface):
        self.iface = iface
        self.plugin_dir = Path(__file__).parent
        self._translator = None
        self.action = None
        self.actionAbout = None
        self.__show_help_action = None

    def __init_translator(self):
        settings = QgsSettings()
        locale = (
            QLocale(settings.value("locale/userLocale", "", type=str))
            if settings.value("locale/overrideFlag", False, type=bool)
            else QLocale.system()
        )
        translator = QTranslator()
        directory = str(self.plugin_dir / "i18n")
        default_locale = QLocale(locale.language())
        if translator.load(
            locale, "points2one", "_", directory
        ) or translator.load(default_locale, "points2one", "_", directory):
            QCoreApplication.installTranslator(translator)
            self._translator = translator

    def initGui(self):
        """Create the menu entries and toolbar icons inside the QGIS GUI."""
        if self.action is not None:
            return

        self.__init_translator()
        icon_path = self.plugin_dir / "icons/qgis_points2one_logo.svg"
        plugin_icon = QIcon(str(icon_path))

        self.action = QAction(
            plugin_icon, "Points2One", self.iface.mainWindow()
        )
        self.action.setWhatsThis(
            self.tr("Create polygons and lines from vertices.")
        )
        self.action.triggered.connect(self.run)
        self.actionAbout = QAction(
            QgsApplication.getThemeIcon("mActionPropertiesWidget.svg"),
            self.tr("About"),
            self.iface.mainWindow(),
        )
        self.actionAbout.triggered.connect(self.about)
        # add toolbar button and menu item
        self.iface.addVectorToolBarIcon(self.action)
        self.iface.addPluginToVectorMenu("&Points2One", self.action)
        self.iface.addPluginToVectorMenu("&Points2One", self.actionAbout)

        for menu_action in self.iface.vectorMenu().actions():
            submenu = menu_action.menu()
            if submenu is not None and self.action in submenu.actions():
                submenu.setIcon(plugin_icon)
                menu_action.setIconVisibleInMenu(True)
                break

        plugin_help_menu = self.iface.pluginHelpMenu()
        if plugin_help_menu is not None:
            self.__show_help_action = QAction(
                plugin_icon, "NextGIS Points2One", plugin_help_menu
            )
            self.__show_help_action.triggered.connect(self.about)
            plugin_help_menu.addAction(self.__show_help_action)

    def unload(self):
        if self.__show_help_action is not None:
            self.__show_help_action.parent().removeAction(
                self.__show_help_action
            )
            self.__show_help_action.triggered.disconnect(self.about)
            self.__show_help_action.deleteLater()
            self.__show_help_action = None

        if self.action is not None:
            self.iface.removePluginVectorMenu("&Points2One", self.action)
            self.iface.removePluginVectorMenu("&Points2One", self.actionAbout)
            self.iface.removeVectorToolBarIcon(self.action)
            self.action.triggered.disconnect(self.run)
            self.actionAbout.triggered.disconnect(self.about)
            self.action.deleteLater()
            self.actionAbout.deleteLater()
            self.action = None
            self.actionAbout = None

        if self._translator is not None:
            QCoreApplication.removeTranslator(self._translator)
            self._translator = None

    def run(self):
        dialog = points2One(self.iface)
        dialog.exec()
        dialog.deleteLater()

    def about(self):
        dialog = AboutDialog(__package__, self.iface.mainWindow())
        dialog.exec()
        dialog.deleteLater()

    def tr(self, message):
        return QCoreApplication.translate("points2one", message)
