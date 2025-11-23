"""
calculate_measurement: compute key indicators over territories from geospatial layers.

Overview
- Load configuration (JSON): input layers, ID field, output folder.
- Read input datasets: territory boundaries and descriptor layers (overlay layers).
- Intersect descriptor layers with territory geometries.
- Compute measurements per territory ID:
  - Polygon → area
  - LineString → length
  - Point/others → count
- Join stats back to the territory layer and export the result to a GeoPackage.

Notes
- Geometries are reprojected to the territory CRS if needed.
- When multiple geometry types are present, we normalize by removing the "Multi" prefix
  to pick a base geometry family (e.g., MultiPolygon → Polygon).
- Missing values are filled with 0 after the final join.
"""
import os
import logging
import json
from typing import Any, Dict, List

import pandas as pd
import geopandas as gp

import project_constants as pc


def get_configuration(config_path: str) -> Dict[str, Any]:
    """Load and parse the JSON configuration file.

    Parameters
    ----------
    config_path : str
        Absolute or relative path to the configuration JSON file.

    Returns
    -------
    Dict[str, Any]
        Configuration dictionary as defined by the README schema.
    """
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_geometry_type(data: gp.GeoDataFrame) -> str:
    """Infer the base geometry type for a GeoDataFrame.

    If multiple geometry types exist, the function removes the "Multi"
    prefix to get the base family (e.g., MultiPolygon → Polygon) and
    returns the first unique family found.

    Parameters
    ----------
    data : geopandas.GeoDataFrame
        Input geodataframe with a geometry column.

    Returns
    -------
    str
        One of "Polygon", "LineString", "Point", etc.

    Raises
    ------
    ValueError
        If no known geometry type can be inferred.
    """
    geom_types = data.geom_type.unique()

    if len(geom_types) == 1:
        return geom_types[0]
    elif len(geom_types) > 1:
        geom_types = list(set([x.replace("Multi", '') for x in geom_types]))
        return geom_types[0]
    else:
        raise ValueError("No known geometry type found in the data.")


def extract(config: Dict[str, Any]) -> Dict[str, Any]:
    """Read input datasets described in the configuration.

    Parameters
    ----------
    config : Dict[str, Any]
        Configuration dict containing a `territory` section, and a list of
        `descriptors`. Each section must define `read_options` compatible with
        `geopandas.read_file`.

    Returns
    -------
    Dict[str, Any]
        A dict with two keys:
        - "territory": original territory config plus a `data` key with the
          loaded GeoDataFrame.
        - "descriptors": list of descriptor dicts enriched with:
            * `data` (GeoDataFrame)
            * `bbox` (territory total bounds)
            * `geom_type` (normalized geometry type)
    """
    territory = config.get("territory", {})
    territory_data = gp.read_file(**territory.get("read_options", {}))

    descriptors_data: List[Dict[str, Any]] = []
    for descriptor in config.get("descriptors", []):
        descriptor_data = gp.read_file(**descriptor.get("read_options", {}))
        descriptors_data.append({
            **descriptor,
            "data": descriptor_data,
            "bbox": territory_data.total_bounds,
            "geom_type": get_geometry_type(descriptor_data)
        })

    return {
        "territory": {
            **territory,
            "data": territory_data
        },
        "descriptors": descriptors_data
    }


def transform(data: Dict[str, Any], logger: logging.Logger) -> gp.GeoDataFrame:
    """Compute per-territory measurements for each descriptor layer.

    For each descriptor, the function intersects it with the territory layer
    then computes a metric based on geometry type:
    - Polygon → area
    - LineString → length
    - Others (e.g., Point) → count (simple feature count)

    Parameters
    ----------
    data : Dict[str, Any]
        Output of `extract`, with loaded GeoDataFrames.
    logger : logging.Logger
        Logger used to emit CRS and processing information.

    Returns
    -------
    geopandas.GeoDataFrame
        Territory GeoDataFrame augmented with one column per descriptor key.
    """
    territory = data.get("territory", {})
    territory_data: gp.GeoDataFrame = territory.get("data", {})
    descriptors: List[Dict[str, Any]] = data.get("descriptors", [])

    results = territory_data.copy()
    for descriptor in descriptors:
        # Ensure shared CRS
        if territory_data.crs != descriptor.get("data").crs:
            logger.warning(f"The CRS of the data {descriptor['key']} is not the same as the territory CRS.")
            descriptor["data"] = descriptor["data"].to_crs(territory_data.crs)
            logger.info(f"The CRS of the data {descriptor['key']} is now {descriptor['data'].crs.to_epsg()}.")

        overlay_data = gp.overlay(descriptor["data"], territory_data, how="intersection", keep_geom_type=True)

        calculation_type = (
            "area" if descriptor.get("geom_type") == "Polygon"
            else "length" if descriptor.get("geom_type") == "LineString" else "count"
        )
        logger.debug(f"Calculating {descriptor['key']} with [{calculation_type.upper()}]...")

        if calculation_type == "area":
            overlay_data["measure_column"] = overlay_data.area
        elif calculation_type == "length":
            overlay_data["measure_column"] = overlay_data.length
        else:
            overlay_data["measure_column"] = 1

        stats = overlay_data.groupby(territory.get("id_field")).agg({"measure_column": "sum"})
        stats.rename(columns={"measure_column": descriptor["key"]}, inplace=True)
        stats[descriptor["key"]] = stats[descriptor["key"]].fillna(0)

        results = pd.merge(results, stats, on=territory.get("id_field"), how="left")

    results = results.fillna(0)
    return results


def run(config_path: str, logger: logging.Logger = logging.getLogger(__name__)) -> None:
    """Run the full ETL pipeline to compute measurements.

    Parameters
    ----------
    config_path : str
        Path to the JSON configuration file.
    logger : logging.Logger, optional
        Logger instance used during processing. Defaults to a module logger.

    Side Effects
    ------------
    Writes a GeoPackage file named `resultat.gpkg` in the configured
    `output_folder` and logs processing details to console and file (when
    executed as a script).
    """
    configuration = get_configuration(config_path)
    print("Start calculate measurement...")

    # Extraction (E)
    data = extract(configuration)

    # Transformation (T)
    result = transform(data, logger)

    # Chargement (L)
    result.to_file(os.path.join(configuration.get("output_folder"), "resultat.gpkg"), driver="GPKG")

    print("End calculate measurement...")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(os.path.join(
                pc.LOGS_FOLDER, "calculate-measurement.log"), mode="w"),
            logging.StreamHandler()
        ]
    )
    config_path = "../configuration/config.json"
    run(config_path)
