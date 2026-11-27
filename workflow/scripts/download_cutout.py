"""Get a cutout with runoff (ERA5) or river discharge (GloFAS) data."""

import sys
from typing import TYPE_CHECKING, Any

import atlite
import geopandas as gpd
import matplotlib.pyplot as plt
from pyproj import CRS
from shapely.geometry import box

if TYPE_CHECKING:
    snakemake: Any


def _plot_cutout(shapes_file: str, cutout_file: str, crs: str, module: str, path: str):
    cutout = atlite.Cutout(cutout_file)
    shapes = gpd.read_parquet(shapes_file).to_crs(crs)

    fig, ax = plt.subplots(layout="constrained")
    shapes.boundary.plot(ax=ax, color="black")
    gpd.GeoSeries([box(*cutout.bounds)], crs=crs).boundary.plot(
        ax=ax, color="red", linewidth=1
    )

    ax.set(title=f"{module.upper()} cutout", xticks=[], yticks=[], xlabel="", ylabel="")
    fig.savefig(path, dpi=200, bbox_inches="tight", pad_inches="layout")
    plt.close(fig)


def download_cutout(
    input_shapes: str,
    crs: str,
    module: str,
    feature: str,
    dx: float,
    padding: float,
    start_year: int,
    end_year: int,
    output_netcdf: str,
):
    """Download one feature of an atlite dataset module for the area of the shapes.

    Args:
        input_shapes (str): user shapes.
        crs (str): geographic CRS of the dataset.
        module (str): atlite dataset module ('era5' or 'glofas').
        feature (str): atlite feature to download ('runoff' or 'discharge').
        dx (float): grid spacing of the cutout [deg].
        padding (float): margin around the bounds of the shapes [deg].
        start_year (int): first year to download.
        end_year (int): year after the last one to download.
        output_netcdf (str): resulting cutout file.
    """
    # Run quick checks before executing the download
    assert CRS(crs).is_geographic

    shapes = gpd.read_parquet(input_shapes)
    shapes = shapes.to_crs(crs)
    bounds = shapes.total_bounds

    cutout = atlite.Cutout(
        path=output_netcdf,
        module=[module],
        x=slice(bounds[0] - padding, bounds[2] + padding),
        y=slice(bounds[1] - padding, bounds[3] + padding),
        dx=dx,
        dy=dx,
        time=slice(f"{start_year}-01-01", f"{end_year - 1}-12-31"),
    )
    cutout.prepare(features=[feature])
    assert cutout.crs == crs


if __name__ == "__main__":
    sys.stderr = open(snakemake.log[0], "w", buffering=1)
    download_cutout(
        input_shapes=snakemake.input.shapes,
        crs=snakemake.params.crs,
        module=snakemake.params.module,
        feature=snakemake.params.feature,
        dx=snakemake.params.dx,
        padding=snakemake.params.padding,
        start_year=snakemake.params.start_year,
        end_year=snakemake.params.end_year,
        output_netcdf=snakemake.output.cutout,
    )
    _plot_cutout(
        shapes_file=snakemake.input.shapes,
        cutout_file=snakemake.output.cutout,
        crs=snakemake.params.crs,
        module=snakemake.params.module,
        path=snakemake.output.plot,
    )
