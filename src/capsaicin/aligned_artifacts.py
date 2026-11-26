"""Render a versioned set of reviewed aggregate figures and tables."""

import json
from pathlib import Path
import shutil
import tempfile
from .final_artifacts import load, verify_inputs


def export_tables(root, config, destination):
    sources = config["table_sources"]
    main = config["main_tables"]
    supporting = config["supplement_tables"]
    expected = {f"Table{i}" for i in range(1, main + 1)} | {
        f"TableS{i}" for i in range(1, supporting + 1)
    }
    identities = {Path(name).stem.split("_")[0] for name in sources}
    if identities != expected or len(sources) != len(expected):
        raise ValueError(f"Expected exactly Table 1-{main} and Tables S1-S{supporting}")
    if any(Path(name).name != name or not name.endswith(".csv") for name in sources):
        raise ValueError("Invalid table export name")
    if not set(sources.values()) <= set(config["inputs"]):
        raise ValueError("All table sources must be declared inputs")
    verify_inputs(root, {"inputs": list(sources.values())})
    destination.mkdir(exist_ok=False)
    for name, source in sources.items():
        shutil.copyfile(root / source, destination / name)


def build(root, config_path, output):
    """Verify all inputs and preserve the exact ten supplied PNGs."""
    from .final_figures import build as render
    from PIL import Image

    root = Path(root).resolve()
    output = Path(output).resolve()
    config_path = Path(config_path).resolve()
    config = load(config_path)
    if output.exists():
        raise FileExistsError(output)
    for protected in [root / "data/aggregate_sources", root / "data/published"]:
        if output == protected or protected.is_relative_to(output):
            raise ValueError("Output would contain a protected data directory")
    if output.is_relative_to(root / "data/aggregate_sources"):
        raise ValueError("Outputs cannot replace reviewed inputs")
    verify_inputs(root, config)
    prior = Path(config["prior_tables"])
    plots = [
        Path(config["plot_inputs"]) / name
        for name in (
            "bounded_means.csv",
            "marker_distribution.csv",
            "GAMM_reference_curves.json",
        )
    ]
    inputs = {Path(source) for source in config["inputs"]}
    if (
        not (set(plots) | {Path(source) for source in config["native_pngs"].values()})
        <= inputs
    ):
        raise ValueError("All plot and native image sources must be declared inputs")
    with tempfile.TemporaryDirectory(prefix="capsaicin-aligned-") as directory:
        stage = Path(directory)
        for path in sorted(inputs):
            if (
                path.parent == prior
                and path.suffix == ".csv"
                and not path.name.startswith("._")
            ):
                shutil.copyfile(root / path, stage / path.name)
        for path in plots:
            shutil.copyfile(root / path, stage / path.name)
        render(
            stage,
            output,
            names=config["figure_names"],
            physiological_label="Sensation",
            reporting_labels=config.get("vector_labels"),
        )
    export_tables(root, config, output / "tables")
    metadata = load(output / "metadata.json")
    for row in metadata:
        source = root / config["native_pngs"][row["id"]]
        shutil.copyfile(source, output / "figures" / (row["id"] + ".png"))
        with Image.open(source) as native:
            row["png_pixels"] = list(native.size)
            row["png_dpi"] = list(native.info.get("dpi", ()))
        row["png_origin"] = "reviewed native document image"
    metadata.sort(key=lambda x: ("S" in x["id"].split("_")[0], x["id"]))
    (output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    index = [
        {
            "id": row["id"],
            **{kind: f"figures/{row['id']}.{kind}" for kind in ["png", "pdf", "svg"]},
        }
        for row in metadata
    ]
    (output / "figure_index.json").write_text(json.dumps(index, indent=2) + "\n")
    lines = [
        "# Aggregate figures and tables",
        "",
        f"Numbering follows the {config['target_revision']} revision.",
        f"{config['main_figures']} main figures, {config['supplement_figures']} supporting figures, "
        f"{config['main_tables']} main tables and {config['supplement_tables']} supporting tables.",
        "Native PNGs match the supplied document images; editable SVG/PDF plots use the same reviewed aggregates.",
        "",
        "## Figures",
        "",
    ]
    for row in index:
        lines.append(
            f"- [{row['id']}]({row['png']}): [PDF]({row['pdf']}), [SVG]({row['svg']})"
        )
    lines.extend(["", "## Tables", ""])
    for name in sorted(config["table_sources"]):
        lines.append(f"- [{Path(name).stem}](tables/{name})")
    lines.extend(
        [
            "",
            "The earlier exports retain historical numbering and results.",
            "The 161-test and 54-test physiological families remain separate; CR1 is the main inference and CR2 a sensitivity.",
            "",
        ]
    )
    (output / "README.md").write_text("\n".join(lines))
    render_record = load(output / "render_manifest.json")
    (output / "render_manifest.json").write_text(
        json.dumps(render_record, indent=2) + "\n"
    )
    verify_inputs(root, config)
    manifest = {
        "version": config["version"],
        "target_revision": config["target_revision"],
        "analysis_as_of": config["analysis_as_of"],
        **{
            key: config[key]
            for key in (
                "main_figures",
                "supplement_figures",
                "main_tables",
                "supplement_tables",
            )
        },
        "new_inference": False,
        "individual_records_used": False,
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest
