"""Calculate the water inflow of relevant powerplants from ERA5 runoff."""

import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import _inflow_m3
import atlite
import geopandas as gpd

if TYPE_CHECKING:
    snakemake: Any

DATASET = "era5"


def powerplants_get_inflow_m3_era5(
    powerplants_file: Path,
    basins_file: Path,
    cutout_file: Path,
    smoothing_hours: str,
    inflow_file: Path,
):
    """Get powerplant inflow from the ERA5 runoff of the upstream basins, using 'atlite'.

    Args:
        powerplants_file (Path): adjusted powerplants file.
        basins_file (Path): global basins file.
        cutout_file (Path): atlite ERA5 cutout fitting the user shapes.
        smoothing_hours (str): smoothing hours in the form '1h'.
        inflow_file (Path): resulting water inflow per powerplant [m3 per hour].
    """
    cutout = atlite.Cutout(path=cutout_file)
    assert cutout.crs.is_geographic
    powerplants = _inflow_m3.read_powerplants_for_atlite(powerplants_file, cutout.crs)
    basins = gpd.read_parquet(basins_file).to_crs(cutout.crs)

    inflow = cutout.hydro(plants=powerplants, hydrobasins=basins, module=DATASET)
    inflow_df = _inflow_m3.to_dataframe(inflow)

    # Smoothen the timeseries to shave peaks and re-scale to the original magnitude
    inflow_smooth = inflow_df.rolling(window=smoothing_hours, min_periods=1).mean()
    inflow_df = (inflow_smooth / inflow_smooth.sum()) * inflow_df.sum()

    _inflow_m3.check_and_save(inflow_df, powerplants.index, DATASET, inflow_file)


if __name__ == "__main__":
    sys.stderr = open(snakemake.log[0], "w", buffering=1)
    powerplants_get_inflow_m3_era5(
        powerplants_file=snakemake.input.adjusted_powerplants,
        basins_file=snakemake.input.basins,
        cutout_file=snakemake.input.cutout,
        smoothing_hours=snakemake.params.smoothing_hours,
        inflow_file=snakemake.output.inflow,
    )
