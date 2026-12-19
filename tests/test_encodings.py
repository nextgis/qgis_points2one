#!/usr/bin/env python

# Copyright 2010 Gregorio Díaz-Marta Mateos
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
# You should have received a copy of the GNU General Public License
# along with This program; if not, write to the Free Software
# Foundation, Inc., 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA


"""Test module encodings."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from qgis.PyQt.QtCore import QSettings

from qgis_points2one import p2o_encodings


class Test_getEncodings(unittest.TestCase):
    """Test function getEncodings."""

    def setUp(self):
        """Run before every test in this class."""
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        settings_path = Path(directory.name) / "settings.ini"
        self.settings = QSettings(
            str(settings_path), QSettings.Format.IniFormat
        )
        settings_patch = patch.object(
            p2o_encodings, "QSettings", return_value=self.settings
        )
        settings_patch.start()
        self.addCleanup(settings_patch.stop)

    def test_getEncodings(self):
        """Basic test of function getEncodings."""
        names = p2o_encodings.getEncodings()
        self.assertIn("UTF-8", names)
        self.assertIn("System", names)

    def test_getDefaultEncoding(self):
        """Basic test of function getDefaultEncoding."""
        encoding = p2o_encodings.getDefaultEncoding()
        self.assertEqual(encoding, "System")
        self.settings.setValue("/UI/encoding", "SomeEncoding")
        encoding = p2o_encodings.getDefaultEncoding()
        self.assertEqual(encoding, "SomeEncoding")

    def test_setDefaultEncoding(self):
        p2o_encodings.setDefaultEncoding("NewEncoding")
        encoding = self.settings.value("/UI/encoding")
        self.assertEqual(encoding, "NewEncoding")


if __name__ == "__main__":
    unittest.main()
