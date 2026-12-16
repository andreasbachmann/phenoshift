from pathlib import Path

from matplotlib import pyplot as plt

from phenoshift.models import PhenologyShift, Taxon

PLOTS_DIR = Path("plots")


def plot_results(
    country: str,
    start_year: int,
    end_year: int,
    taxon: Taxon,
    phenology_shift: PhenologyShift,
) -> Path:

    sorted_temps = sorted(phenology_shift.temperatures)
    predicted_days = [
        phenology_shift.slope * t + phenology_shift.intercept for t in sorted_temps
    ]
    plt.scatter(
        phenology_shift.temperatures,
        phenology_shift.emergence_days,
        c=phenology_shift.temperatures,
        cmap="RdBu_r",
        s=80,
        edgecolors="black",
        linewidths=0.8,
        zorder=3,
    )
    label = f"Shift: {phenology_shift.slope:+.1f} days/°C\nR² = {phenology_shift.correlation**2:.2f} (r = {phenology_shift.correlation:.2f})"
    plt.plot(sorted_temps, predicted_days, color="crimson", linestyle="--", label=label)
    plt.legend()
    plt.grid(True, linestyle=":", alpha=0.5)
    plt.xlabel("Spring Temp (°C)")
    plt.ylabel("Emergence Day")
    plt.title(f"PhenoShift for {taxon.canonical_name}")
    PLOTS_DIR.mkdir(exist_ok=True)
    attributes = [
        taxon.canonical_name.lower().replace(" ", "-"),
        country.lower(),
        f"{start_year}-{end_year}",
        "phenoshift.png",
    ]
    filename = "_".join(attributes)
    filepath = PLOTS_DIR / filename
    plt.savefig(filepath, dpi=300, bbox_inches="tight")
    plt.close()
    return filepath
