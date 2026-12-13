# CY-Antibio-Tech project
# This program reads one laboratory CSV file, filters its data,
# creates three filtered CSV files and saves three scientific graphs.

import os
import math
import matplotlib.pyplot as plt


# -----------------------------------------------------------------------------
# Constants used by the program
# -----------------------------------------------------------------------------
INPUT_FILES = {
    "1": "input/data_small.csv",
    "2": "input/data_normal.csv",
    "3": "input/data_big.csv"
}

OUTPUT_FOLDER = "output"
IMAGE_FOLDER = "images"

# The laboratory CSV uses a semicolon as its column separator.
SEPARATOR = ";"

# These are the exact column names found in the supplied CSV files.
MOUSE_COLUMN = "mouse_ID"
TREATMENT_COLUMN = "treatment"
DAY_COLUMN = "experimental_day"
AGE_COLUMN = "mouse_age_days"
SITE_COLUMN = "sample_site"
COUNT_COLUMN = "counts_live_bacteria_per_wet_g"

ANTIBIOTIC_COLOR = "#f28e8e"
PLACEBO_COLOR = "#9696f5"


# -----------------------------------------------------------------------------
# Read the input CSV file
# -----------------------------------------------------------------------------
def read_csv_file(file_path):
    """Read a semicolon-separated CSV file and return its rows."""
    rows = []

    file_descriptor = open(file_path, "r", encoding="utf-8-sig")
    header_line = file_descriptor.readline()
    headers = header_line.replace("\n", "").replace("\r", "").split(SEPARATOR)

    line = file_descriptor.readline()
    while line != "":
        line = line.replace("\n", "").replace("\r", "")
        if line != "":
            values = line.split(SEPARATOR)
            row = {}
            for index in range(len(headers)):
                if index < len(values):
                    row[headers[index]] = values[index]
            rows.append(row)
        line = file_descriptor.readline()

    file_descriptor.close()
    return rows


# -----------------------------------------------------------------------------
# Write a CSV file
# -----------------------------------------------------------------------------
def write_csv_file(file_path, headers, rows):
    """Write selected columns into a semicolon-separated CSV file."""
    file_descriptor = open(file_path, "w", encoding="utf-8", newline="")
    file_descriptor.write(SEPARATOR.join(headers) + "\n")

    for row in rows:
        values = []
        for header in headers:
            values.append(str(row[header]))
        file_descriptor.write(SEPARATOR.join(values) + "\n")

    file_descriptor.close()


# -----------------------------------------------------------------------------
# Convert a bacterial count into its base-10 logarithm
# -----------------------------------------------------------------------------
def get_log_count(count):
    """Return log10 of a positive bacterial count."""
    count_value = float(count)
    if count_value <= 0:
        raise ValueError("Bacterial counts must be strictly positive.")
    return math.log10(count_value)


# -----------------------------------------------------------------------------
# Prepare and export fecal (Colon) measurements
# -----------------------------------------------------------------------------
def prepare_fecal_data(rows):
    """Keep Colon measurements and the four columns needed for the curves."""
    selected_rows = []

    for row in rows:
        if row[SITE_COLUMN].lower() == "colon":
            selected_rows.append({
                MOUSE_COLUMN: row[MOUSE_COLUMN],
                TREATMENT_COLUMN: row[TREATMENT_COLUMN],
                DAY_COLUMN: row[DAY_COLUMN],
                COUNT_COLUMN: row[COUNT_COLUMN]
            })

    selected_rows.sort(key=lambda item: (item[TREATMENT_COLUMN],
                                         item[MOUSE_COLUMN],
                                         int(item[DAY_COLUMN])))
    return selected_rows


def create_fecal_graph(rows, image_path):
    """Draw individual mouse curves, group means and min/max shaded areas."""
    figure, axes = plt.subplots(figsize=(10, 7))

    for treatment in ["Antibiotic", "Placebo"]:
        color = ANTIBIOTIC_COLOR if treatment == "Antibiotic" else PLACEBO_COLOR
        treatment_rows = [row for row in rows
                          if row[TREATMENT_COLUMN] == treatment]

        mouse_ids = []
        for row in treatment_rows:
            if row[MOUSE_COLUMN] not in mouse_ids:
                mouse_ids.append(row[MOUSE_COLUMN])

        # Draw one thin line for each mouse.
        for mouse_id in mouse_ids:
            mouse_rows = [row for row in treatment_rows
                          if row[MOUSE_COLUMN] == mouse_id]
            mouse_rows.sort(key=lambda item: int(item[DAY_COLUMN]))
            x_values = [int(row[DAY_COLUMN]) for row in mouse_rows]
            y_values = [get_log_count(row[COUNT_COLUMN]) for row in mouse_rows]
            axes.plot(x_values, y_values, color=color, alpha=0.25,
                      linewidth=1, label="_nolegend_")

        # Calculate the minimum, maximum and mean for each experimental day.
        days = []
        for row in treatment_rows:
            day = int(row[DAY_COLUMN])
            if day not in days:
                days.append(day)
        days.sort()

        minimum_values = []
        maximum_values = []
        mean_values = []
        for day in days:
            day_values = []
            for row in treatment_rows:
                if int(row[DAY_COLUMN]) == day:
                    day_values.append(get_log_count(row[COUNT_COLUMN]))

            minimum_values.append(min(day_values))
            maximum_values.append(max(day_values))
            mean_values.append(sum(day_values) / len(day_values))

        axes.fill_between(days, minimum_values, maximum_values,
                          color=color, alpha=0.30, label=treatment)
        axes.plot(days, mean_values, color=color, linewidth=2,
                  linestyle="--", label=treatment + " mean")

    axes.set_title("Fecal live bacteria", fontsize=16)
    axes.set_xlabel("Experimental day", fontsize=12)
    axes.set_ylabel("log10(live bacteria/wet g)", fontsize=12)
    axes.grid(True, linestyle="--", alpha=0.6)
    axes.legend(loc="best")
    figure.tight_layout()
    figure.savefig(image_path, dpi=300)
    plt.close(figure)


# -----------------------------------------------------------------------------
# Prepare and export intestinal measurements at 21 days of age
# -----------------------------------------------------------------------------
def prepare_site_data(rows, sample_site):
    """Keep one intestinal site and measurements made at mouse age 21 days."""
    selected_rows = []

    for row in rows:
        if (row[SITE_COLUMN].lower() == sample_site.lower()
                and int(row[AGE_COLUMN]) == 21):
            selected_rows.append({
                TREATMENT_COLUMN: row[TREATMENT_COLUMN],
                COUNT_COLUMN: row[COUNT_COLUMN]
            })

    selected_rows.sort(key=lambda item: item[TREATMENT_COLUMN])
    return selected_rows


def create_boxplot(rows, sample_site, image_path):
    """Draw one boxplot per treatment and show every individual sample."""
    antibiotic_values = []
    placebo_values = []

    for row in rows:
        value = get_log_count(row[COUNT_COLUMN])
        if row[TREATMENT_COLUMN] == "Antibiotic":
            antibiotic_values.append(value)
        elif row[TREATMENT_COLUMN] == "Placebo":
            placebo_values.append(value)

    figure, axes = plt.subplots(figsize=(9, 7))
    box_data = [antibiotic_values, placebo_values]
    box = axes.boxplot(box_data, patch_artist=True, tick_labels=["Antibiotic", "Placebo"])

    box["boxes"][0].set_facecolor(ANTIBIOTIC_COLOR)
    box["boxes"][1].set_facecolor(PLACEBO_COLOR)
    for median in box["medians"]:
        median.set_color("#555555")

    # Add the individual measurements on top of the boxes.
    for position, values, color in [
        (1, antibiotic_values, ANTIBIOTIC_COLOR),
        (2, placebo_values, PLACEBO_COLOR)
    ]:
        point_positions = []
        for index in range(len(values)):
            # A small deterministic offset prevents points from hiding each other.
            offset = ((index % 5) - 2) * 0.045
            point_positions.append(position + offset)
        axes.scatter(point_positions, values, color=color, alpha=0.75,
                     edgecolors="white", zorder=3)

    axes.set_title(sample_site.capitalize() + " live bacteria", fontsize=16)
    axes.set_xlabel("Treatment", fontsize=12)
    axes.set_ylabel("log10(live bacteria/wet g)", fontsize=12)
    axes.grid(True, axis="y", linestyle="--", alpha=0.6)
    figure.tight_layout()
    figure.savefig(image_path, dpi=300)
    plt.close(figure)


# -----------------------------------------------------------------------------
# Main program
# -----------------------------------------------------------------------------
def main():
    """Select an input dataset and generate the three outputs and graphs."""
    print("CY-Antibio-Tech")
    print("Choose the dataset to analyse:")
    print("1 - Small")
    print("2 - Normal")
    print("3 - Big")

    choice = input("Your choice: ")
    while choice not in INPUT_FILES:
        print("Please enter 1, 2 or 3.")
        choice = input("Your choice: ")

    input_path = INPUT_FILES[choice]
    if not os.path.exists(input_path):
        print("Input file not found: " + input_path)
        return

    # Create output folders if they do not already exist.
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    os.makedirs(IMAGE_FOLDER, exist_ok=True)

    print("Reading data...")
    all_rows = read_csv_file(input_path)

    # Fecal graph and its filtered CSV file.
    fecal_rows = prepare_fecal_data(all_rows)
    write_csv_file(OUTPUT_FOLDER + "/fecal_data.csv",
                   [MOUSE_COLUMN, TREATMENT_COLUMN, DAY_COLUMN, COUNT_COLUMN],
                   fecal_rows)
    create_fecal_graph(fecal_rows, IMAGE_FOLDER + "/fecal_graph.png")

    # Cecal graph and its filtered CSV file.
    cecal_rows = prepare_site_data(all_rows, "Caecum")
    write_csv_file(OUTPUT_FOLDER + "/cecal_data.csv",
                   [TREATMENT_COLUMN, COUNT_COLUMN], cecal_rows)
    create_boxplot(cecal_rows, "Cecal", IMAGE_FOLDER + "/cecal_graph.png")

    # Ileal graph and its filtered CSV file.
    ileal_rows = prepare_site_data(all_rows, "Ileum")
    write_csv_file(OUTPUT_FOLDER + "/ileal_data.csv",
                   [TREATMENT_COLUMN, COUNT_COLUMN], ileal_rows)
    create_boxplot(ileal_rows, "Ileal", IMAGE_FOLDER + "/ileal_graph.png")

    print("Done! Three CSV files were saved in 'output'.")
    print("Three graphs were saved in 'images'.")
  


if __name__ == "__main__":
    main()
