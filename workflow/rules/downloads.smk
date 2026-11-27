"""Rules to used to download automatic resource files."""


rule download_eia:
    output:
        zipfile="<resources>/automatic/eia/EIA-INTL.zip",
    log:
        "<logs>/download_eia.log",
    localrule: True
    conda:
        "../envs/module.yaml"
    params:
        url=internal["resources"]["automatic"]["EIA"],
    message:
        "Download the EIA International energy statistics in bulk."
    shell:
        'curl -fsSLo {output.zipfile:q} "{params.url}" 2>{log:q}'


rule download_basin:
    output:
        path="<resources>/automatic/hydrobasins/{continent}.zip",
    log:
        "<logs>/download_basin_{continent}.log",
    wildcard_constraints:
        continent="|".join(internal["continent_codes"]),
    localrule: True
    conda:
        "../envs/module.yaml"
    params:
        url=lambda wc: internal["resources"]["automatic"]["HydroBASINS"].format(
            continent=wc.continent
        ),
    message:
        "Downloading HydroBASINS file for '{wildcards.continent}'."
    shell:
        'curl -fsSLo {output.path:q} "{params.url}" 2>{log:q}'


rule download_cutout:
    input:
        shapes="<shapes>",
    output:
        cutout="<resources>/automatic/shapes/{shapes}/cutout.nc",
        plot=report(
            "<resources>/automatic/shapes/{shapes}/cutout.png",
            caption="../report/cutout.rst",
            category="Hydropower module",
        ),
    log:
        "<logs>/{shapes}/download_cutout.log",
    localrule: True
    conda:
        "../envs/module.yaml"
    params:
        crs=internal["era5_crs"],
        module="era5",
        feature="runoff",
        dx=internal["cutout_dx"]["era5"],
        padding=0,
        start_year=config["years"]["start"],
        end_year=config["years"]["end"],
    message:
        "Downloading runoff cutout from {params.start_year}-01-01 to {params.end_year}-12-31."
    script:
        "../scripts/download_cutout.py"


rule download_cutout_glofas:
    input:
        shapes="<shapes>",
    output:
        cutout="<resources>/automatic/shapes/{shapes}/cutout_glofas.nc",
        plot=report(
            "<resources>/automatic/shapes/{shapes}/cutout_glofas.png",
            caption="../report/cutout_glofas.rst",
            category="Hydropower module",
        ),
    log:
        "<logs>/{shapes}/download_cutout_glofas.log",
    localrule: True
    conda:
        "../envs/module.yaml"
    params:
        crs=internal["era5_crs"],
        module="glofas",
        feature="discharge",
        dx=internal["cutout_dx"]["glofas"],
        # One cell around the shapes, so that powerplants at their border have their nearest cell
        padding=internal["cutout_dx"]["glofas"],
        start_year=config["years"]["start"],
        end_year=config["years"]["end"],
    message:
        "Downloading GloFAS river discharge cutout from {params.start_year}-01-01 to {params.end_year}-12-31."
    script:
        "../scripts/download_cutout.py"
