# PhenoShift

Do spring species emerge earlier in warmer years, and by how many days per °C?

`phenoshift` is a small Python command-line tool that tests this question on public observation and weather archives. Given a species' scientific name, a country code, and a range of years, it pulls yearly sighting days from [GBIF](https://www.gbif.org/) and spring temperatures from the [Open-Meteo Historical Weather API](https://open-meteo.com/), then estimates the shift in emergence timing in days per °C.

## Example: Orange-tip butterfly (*Anthocharis cardamines*)

The orange-tip is a widespread European butterfly that  responds strongly to spring temperatures.

```bash
uv run phenoshift --name "Anthocharis cardamines" --country CH --start-year 2006 --end-year 2024 --plot
```

Across 19 springs and 65,914 GBIF records in Switzerland (`2006–2024`, spring temperature measured at `47.0° N, 7.9° E`), the 10th-percentile emergence date shifts earlier by **4.5 days per °C** (`r = -0.84`, `R² = 0.70`).

![Terminal output for Anthocharis cardamines in Switzerland (2006–2024)](docs/anthocharis-cardamines_ch_2006-2024_terminal.png)

## Installation & Usage

Requires Python 3.13+ and [`uv`](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/andreasbachmann/phenoshift.git
cd phenoshift
uv sync
```

Run a query:

```bash
uv run phenoshift --name "Anthocharis cardamines" --country CH --start-year 2006 --end-year 2024
```

| Option | Required | Description |
| :--- | :--- | :--- |
| `--name` | Yes | Scientific name of the species (e.g. `"Anthocharis cardamines"`) |
| `--country` | Yes | Two-letter ISO country code (e.g. `DE`, `CH`, `NL`) |
| `--start-year` | Yes | First year of the time series |
| `--end-year` | Yes | Last year of the time series |
| `--plot` | No | Also save a `300 dpi` scatter and regression plot under `plots/` |

## How It Works

1. **Name resolution:** Matches `--name` against GBIF (`/v2/species/match`) and only accepts `SPECIES` or `SUBSPECIES` matches with confidence `>= 80`.
2. **Yearly sighting counts:** Queries GBIF (`/v1/occurrence/search`) year by year for georeferenced observations without spatial issues. Instead of downloading thousands of individual records per page, it requests GBIF's `startDayOfYear` facet (days 1-366) to retrieve the daily sighting counts for an entire year in one API call.
3. **10th-percentile emergence day:** Defines each year's emergence at the **10th percentile** of sighting days (the day when the first 10% of sightings have been recorded), skipping years with fewer than 10 observations and requiring at least 3 valid years.
4. **Spring temperature & local caching:** Rounds coordinates from up to 100 occurrences per year to two decimal places (0.01°), keeps unique locations in a set, takes their mean (lat, lon), and queries Open-Meteo for mean daily 2 m temperature between **March 1 and April 15** (`03-01` to `04-15`). Responses are cached locally under `.cache/` (`occurrence_cache.json` and `weather_cache.json`) so repeated runs do not hit either API again.
5. **Trend estimate:** Fits an ordinary linear regression of emergence day against spring temperature (`days / °C`) and reports Pearson `r` and `R²` alongside a warming-stripe terminal timeline.

## Limitations

- **Unstandardized sightings:** GBIF records come from public reporting apps rather than standardized field surveys.
- **Single weather coordinate per country:** Averaging sightings into one mean coordinate merges warm lowland valleys and colder higher elevations into a single temperature series. This approximation works best for smaller countries or regions with relatively uniform terrain.
- **Fixed spring window (`March 1 – April 15`):** Tuned for early spring temperate Northern Hemisphere species; late-summer species, high-alpine populations, and Southern Hemisphere seasons need a different temperature window.
