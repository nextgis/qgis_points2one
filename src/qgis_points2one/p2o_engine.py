# -----------------------------------------------------------
#
# Points2One
# Copyright (C) 2010 Pavol Kapusta <pavol.kapusta@gmail.com>
# Copyright (C) 2010, 2013, 2015 Goyo <goyodiaz@gmail.com>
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

from itertools import groupby
from pathlib import Path

from qgis.core import (
    Qgis,
    QgsFeature,
    QgsGeometry,
    QgsPoint,
    QgsPointXY,
    QgsProject,
    QgsVectorFileWriter,
)

from qgis_points2one.p2o_errors import P2OError


class Engine:
    """Data processing for Point2One."""

    def __init__(
        self,
        layer,
        fname,
        encoding,
        wkb_type,
        close_lines,
        group_field=None,
        sort_fields=None,
        hook=None,
    ):
        self.layer = layer
        self.fname = fname
        self.encoding = encoding
        self.wkb_type = wkb_type
        self.close_lines = close_lines
        self.group_field = group_field
        self.sort_fields = sort_fields
        self.hook = hook
        self.logger = []

    def run(self):
        """Create the output shapefile."""
        output_path = Path(self.fname)
        if output_path.suffix.lower() != ".shp":
            output_path = Path(f"{output_path}.shp")
        if output_path.is_file() and not QgsVectorFileWriter.deleteShapeFile(
            str(output_path)
        ):
            raise P2OError(
                f'Unable to delete existing shapefile "{output_path}"'
            )

        provider = self.layer.dataProvider()
        options = QgsVectorFileWriter.SaveVectorOptions()
        options.driverName = "ESRI Shapefile"
        options.fileEncoding = self.encoding
        writer = QgsVectorFileWriter.create(
            str(output_path),
            provider.fields(),
            self.wkb_type,
            self.layer.crs(),
            QgsProject.instance().transformContext(),
            options,
        )
        try:
            if writer.hasError() != QgsVectorFileWriter.WriterError.NoError:
                raise P2OError(writer.errorMessage())
            for feature in self.iter_features():
                if not writer.addFeature(feature):
                    raise P2OError(writer.lastError())
        finally:
            del writer

    def iter_features(self):
        """Iterate over features with vertices in the input layer.

        For each consecutive group of points with the same value for the
        given attribute, yields a feature (polygon o polyline depending
        on wkb_ype) with vertices in those points.

        """
        for key, points in self.iter_groups():
            try:
                feature = self.make_feature(points)
            except ValueError as e:
                message = f"Key value {key}: {e}"
                self.log_warning(message)
            else:
                yield feature

    def iter_groups(self):
        """Iterate over the input layer grouping by attribute.

        Returns an iterator of (key, points) pairs where key is the
        attribute value and points is an iterator of (QgsPoint,
        attributeMap) pairs.

        """
        points = self.iter_points()
        provider = self.layer.dataProvider()

        # sorting
        for field in reversed(self.sort_fields or ()):
            attr_idx = provider.fieldNameIndex(field)
            points = sorted(points, key=lambda p, idx=attr_idx: p[1][idx])

        # grouping
        if self.group_field is not None:
            attr_idx = provider.fieldNameIndex(self.group_field)
            if attr_idx < 0:
                msg = f'Unknown attribute "{self.group_field}"'
                raise P2OError(msg)
            return groupby(points, lambda p: p[1][attr_idx])
        else:
            return [(None, points)]

    def iter_points(self):
        """Iterate over the features of the input layer.

        Yields pairs of the form (QgsPoint, attributeMap).
        Each time a vertice is read hook is called.

        """
        provider = self.layer.dataProvider()
        features = provider.getFeatures()
        feature = QgsFeature()
        while features.nextFeature(feature):
            if self.hook is not None:
                self.hook()
            geom = feature.geometry().asPoint()
            attributes = feature.attributes()
            yield (QgsPoint(geom.x(), geom.y()), attributes)

    def make_feature(self, points):
        """Return a feature with given vertices.

        Vertices are given as (QgsPoint, attributeMap) pairs. Returned
        feature is polygon or polyline depending on wkb_type.

        """
        point_list = []
        for point in points:
            point_list.append(
                QgsPointXY(point[0])
                if self.wkb_type == Qgis.WkbType.Polygon
                else point[0]
            )
        attributes = point[1]
        feature = QgsFeature()
        if self.wkb_type == Qgis.WkbType.LineString:
            if len(point_list) < 2:
                raise ValueError(
                    f"Can't make a polyline out of {len(point_list)} points"
                )
            if (
                len(point_list) > 2
                and self.close_lines
                and point_list[0] != point_list[-1]
            ):
                point_list.append(point_list[0])
            feature.setGeometry(QgsGeometry.fromPolyline(point_list))
        elif self.wkb_type == Qgis.WkbType.Polygon:
            if len(point_list) < 3:
                raise ValueError(
                    f"Can't make a polygon out of {len(point_list)} points"
                )
            geom = QgsGeometry.fromPolygonXY([point_list])
            feature.setGeometry(geom)
        else:
            raise ValueError(f"Invalid geometry type: {self.wkb_type}.")
        feature.setAttributes(attributes)
        return feature

    def log_warning(self, message):
        """Log a warning."""
        self.logger.append(message)

    def get_logger(self):
        """Return the list of logged warnings."""
        return self.logger
