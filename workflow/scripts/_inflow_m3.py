"""Shared steps to obtain the water inflow [m3] of each powerplant with atlite."""

from pathlib import Path

import _schemas
import geopandas as gpd
import pandas as pd
import xarray as xr


def read_powerplants_for_atlite(powerplants_file: str | Path, crs) -> pd.DataFrame:
    """Read the adjusted powerplants in the format expected by atlite.

    Args:
        powerplants_file (str | Path): adjusted powerplants file.
        crs: geographic CRS of the cutout (atlite does not support CRS conversion).

    Returns:
        pd.DataFrame: powerplants with 'lon' and 'lat' columns, indexed by 'plant'.
    """
    powerplants = gpd.read_parquet(powerplants_file)
    powerplants = _schemas.PowerplantSchema.validate(powerplants)
    powerplants = powerplants.to_crs(crs)

    powerplants["lon"] = powerplants.geometry.x
    powerplants["lat"] = powerplants.geometry.y
    return (
        powerplants.drop("geometry", axis="columns")
        .set_index("powerplant_id")
        .rename_axis("plant")
    )


def to_dataframe(inflow: xr.DataArray) -> pd.DataFrame:
    """Convert an atlite inflow array to a (time, powerplant_id) DataFrame."""
    return inflow.rename(plant="powerplant_id").to_pandas().T


def check_and_save(
    inflow: pd.DataFrame,
    powerplant_ids: pd.Index,
    dataset: str,
    inflow_file: str | Path,
):
    """Check the water inflow of every powerplant and save it.

    Args:
        inflow (pd.DataFrame): water inflow [m3 per timestep] (row: time, column: powerplant_id).
        powerplant_ids (pd.Index): powerplants that must be in the result.
        dataset (str): name of the source dataset.
        inflow_file (str | Path): resulting file.

    Raises:
        ValueError: the powerplants do not match, or some have no inflow at all.
    """
    if set(inflow.columns) != set(powerplant_ids):
        raise ValueError(
            f"Inflow powerplants do not match the requested ones. "
            f"Missing: {sorted(set(powerplant_ids) - set(inflow.columns))}. "
            f"Unexpected: {sorted(set(inflow.columns) - set(powerplant_ids))}."
        )
    no_flow = inflow.columns[~(inflow.fillna(0) > 0).any()]
    if not no_flow.empty:
        raise ValueError(f"No {dataset} inflow for powerplants: {no_flow.to_list()}")

    inflow = _schemas.PowerplantTimeseriesSchema.validate(inflow)
    inflow.attrs = {
        "long_name": "Water inflow",
        "units": "cubic_meter",
        "dataset": dataset,
    }
    inflow.to_parquet(inflow_file)
