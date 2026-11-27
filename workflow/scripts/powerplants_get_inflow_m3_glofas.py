"""Calculate the water inflow of relevant powerplants from GloFAS river discharge."""

import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import _schemas
import atlite
import geopandas as gpd

if TYPE_CHECKING:
    snakemake: Any

SECONDS_PER_HOUR = 3600


def powerplants_get_inflow_m3_glofas(
    powerplants_file: Path, cutout_file: Path, inflow_file: Path
):
    """Get powerplant inflow from the GloFAS discharge of the nearest grid cell, using 'atlite'.

    atlite interpolates the daily discharge onto the hourly time index of the cutout.

    Args:
        powerplants_file (Path): adjusted powerplants file.
        cutout_file (Path): atlite GloFAS cutout fitting the user shapes.
        inflow_file (Path): resulting water inflow per powerplant [m3 per hour].

    Raises:
        ValueError: the GloFAS cell nearest to a powerplant has no discharge (e.g., a sea cell).
    """
    powerplants = gpd.read_parquet(powerplants_file)
    powerplants = _schemas.PowerplantSchema.validate(powerplants)

    cutout = atlite.Cutout(path=cutout_file)
    # atlite does not support CRS conversion, adapt data to it instead
    assert cutout.crs.is_geographic
    powerplants = powerplants.to_crs(cutout.crs)

    # Re-format for atlite, which names the plant dimension 'plant'
    powerplants["lon"] = powerplants.geometry.x
    powerplants["lat"] = powerplants.geometry.y
    powerplants = (
        powerplants.drop("geometry", axis="columns")
        .set_index("powerplant_id")
        .rename_axis("plant")
    )
    # Discharge [m3/s] of the nearest GloFAS cell
    # TODO: snap powerplants to the GloFAS river network before this step (see issue #26).
    # The nearest cell may lie on another river (e.g., a tributary instead of the main one).
    discharge = cutout.hydro(plants=powerplants, module="glofas")
    discharge = discharge.rename(plant="powerplant_id").to_pandas().T

    no_flow = discharge.columns[~(discharge.fillna(0) > 0).any()]
    if not no_flow.empty:
        raise ValueError(
            f"No GloFAS discharge at the grid cell nearest to: {no_flow.to_list()}"
        )

    inflow_df = discharge * SECONDS_PER_HOUR
    inflow_df.attrs = {"long_name": "Water inflow", "units": "cubic_meter"}
    inflow_df.to_parquet(inflow_file)


if __name__ == "__main__":
    sys.stderr = open(snakemake.log[0], "w", buffering=1)
    powerplants_get_inflow_m3_glofas(
        powerplants_file=snakemake.input.adjusted_powerplants,
        cutout_file=snakemake.input.cutout,
        inflow_file=snakemake.output.inflow,
    )
