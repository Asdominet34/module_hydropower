"""Calculate the water inflow of relevant powerplants from GloFAS river discharge."""

import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import _inflow_m3
import atlite

if TYPE_CHECKING:
    snakemake: Any

DATASET = "glofas"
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
    """
    cutout = atlite.Cutout(path=cutout_file)
    assert cutout.crs.is_geographic
    powerplants = _inflow_m3.read_powerplants_for_atlite(powerplants_file, cutout.crs)

    # Discharge [m3/s] of the nearest GloFAS cell
    # TODO: snap powerplants to the GloFAS river network before this step (see issue #26).
    # The nearest cell may lie on another river (e.g., a tributary instead of the main one).
    discharge = cutout.hydro(plants=powerplants, module=DATASET)
    inflow_df = _inflow_m3.to_dataframe(discharge) * SECONDS_PER_HOUR

    _inflow_m3.check_and_save(inflow_df, powerplants.index, DATASET, inflow_file)


if __name__ == "__main__":
    sys.stderr = open(snakemake.log[0], "w", buffering=1)
    powerplants_get_inflow_m3_glofas(
        powerplants_file=snakemake.input.adjusted_powerplants,
        cutout_file=snakemake.input.cutout,
        inflow_file=snakemake.output.inflow,
    )
