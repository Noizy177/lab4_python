import os
import pandas as pd


CSV_URL = "https://raw.githubusercontent.com/mledoze/countries/master/dist/countries.csv"
BASE_DIR = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE_DIR, "data")
EXPORTS_DIR = os.path.join(BASE_DIR, "exports")
CSV_LOCAL_PATH = os.path.join(DATA_DIR, "countries.csv")
EXCEL_PATH = os.path.join(EXPORTS_DIR, "countries_selected.xlsx")


def safe_text(value):
    if pd.isna(value):
        return ""
    return str(value).strip()


def parse_lat(value):
    text = safe_text(value)
    if text == "":
        return None

    parts = text.split(",")
    if len(parts) >= 2:
        try:
            return float(parts[0])
        except:
            return None

    return None


def parse_lon(value):
    text = safe_text(value)
    if text == "":
        return None

    parts = text.split(",")
    if len(parts) >= 2:
        try:
            return float(parts[1])
        except:
            return None

    return None


def get_capital(value):
    text = safe_text(value)
    return text


def get_languages_text(value):
    return safe_text(value)


def is_french_country(value):
    text = safe_text(value).lower()
    languages = [x.strip() for x in text.split(",") if x.strip() != ""]
    return "french" in languages


def get_currency_text(value):
    return safe_text(value)


def is_true_value(value):
    text = safe_text(value).lower()
    return text in ["1", "true"]


def is_island_state(row):
    landlocked_text = safe_text(row["landlocked"]).lower()
    borders_text = safe_text(row["borders"])
    independent_value = safe_text(row["independent"]).lower()
    unmember_value = safe_text(row["unMember"]).lower()

    if landlocked_text in ["1", "true"]:
        return False

    if borders_text != "":
        return False

    # Берем только более похожие на государства объекты
    if independent_value in ["1", "true"] or unmember_value in ["1", "true"]:
        return True

    return False


def print_table(title, df_part, columns):
    print()
    print(title)

    if df_part is None or len(df_part) == 0:
        print("Нет данных")
    else:
        print(df_part[columns].to_string(index=False))

    print()


def run_task8():
    print()
    print("Задание 8. pandas")
    print()

    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(EXPORTS_DIR, exist_ok=True)

    df = pd.read_csv(CSV_URL)
    df.to_csv(CSV_LOCAL_PATH, index=False, encoding="utf-8-sig")

    print("CSV загружен и сохранен в:")
    print(CSV_LOCAL_PATH)
    print()

    name_col = "name.common"
    capital_col = "capital"
    area_col = "area"
    population_col = "population"
    languages_col = "languages"
    currencies_col = "currencies"
    latlng_col = "latlng"

    if name_col not in df.columns:
        print("Не найден столбец name.common")
        return

    df["capital_name"] = df[capital_col].apply(get_capital) if capital_col in df.columns else ""
    df["languages_text"] = df[languages_col].apply(get_languages_text) if languages_col in df.columns else ""
    df["currency_text"] = df[currencies_col].apply(get_currency_text) if currencies_col in df.columns else ""
    df["latitude"] = df[latlng_col].apply(parse_lat) if latlng_col in df.columns else None
    df["longitude"] = df[latlng_col].apply(parse_lon) if latlng_col in df.columns else None
    df["is_french"] = df[languages_col].apply(is_french_country) if languages_col in df.columns else False

    if "landlocked" in df.columns and "borders" in df.columns and "independent" in df.columns and "unMember" in df.columns:
        df["is_island"] = df.apply(is_island_state, axis=1)
    else:
        df["is_island"] = False

    # Для площади убираем некорректные отрицательные значения
    if area_col in df.columns:
        area_df = df[df[area_col] >= 0].copy()
    else:
        area_df = None

    # 1) 10 самых маленьких и самых больших по территории
    if area_df is not None:
        smallest_area = area_df.nsmallest(10, area_col)
        largest_area = area_df.nlargest(10, area_col)

        print_table(
            "1. 10 самых маленьких стран по территории:",
            smallest_area,
            [name_col, area_col]
        )

        print_table(
            "1. 10 самых больших стран по территории:",
            largest_area,
            [name_col, area_col]
        )
    else:
        print("1. Столбец area отсутствует, пункт пропущен.")
        print()

    # 2) 10 самых маленьких и самых больших по населению
    if population_col in df.columns:
        smallest_population = df.nsmallest(10, population_col)
        largest_population = df.nlargest(10, population_col)

        print_table(
            "2. 10 самых маленьких стран по населению:",
            smallest_population,
            [name_col, population_col]
        )

        print_table(
            "2. 10 самых больших стран по населению:",
            largest_population,
            [name_col, population_col]
        )
    else:
        print("2. Столбец population отсутствует, пункт пропущен.")
        print()

    # 3) Франкоязычные страны
    if languages_col in df.columns:
        francophone = df[df["is_french"]].sort_values(name_col)

        print_table(
            "3. Франкоязычные страны:",
            francophone,
            [name_col, "languages_text"]
        )
    else:
        print("3. Столбец languages отсутствует, пункт пропущен.")
        print()

    # 4) Только островные государства
    if "is_island" in df.columns:
        island_states = df[df["is_island"]].sort_values(name_col)

        print_table(
            "4. Островные государства:",
            island_states,
            [name_col, "capital_name"]
        )
    else:
        print("4. Нет данных для определения островных государств, пункт пропущен.")
        print()

    # 5) Страны южного полушария
    if latlng_col in df.columns:
        south_states = df[df["latitude"].notna() & (df["latitude"] < 0)].sort_values(name_col)

        print_table(
            "5. Страны южного полушария:",
            south_states,
            [name_col, "latitude"]
        )
    else:
        print("5. Столбец latlng отсутствует, пункт пропущен.")
        print()

    # Группировка по первой букве
    df["first_letter"] = df[name_col].astype(str).str[0].str.upper()
    grouped_by_letter = df.groupby("first_letter").size().reset_index(name="count")

    print_table(
        "Группировка по первой букве:",
        grouped_by_letter.sort_values("first_letter"),
        ["first_letter", "count"]
    )

    # Группировка по населению
    if population_col in df.columns:
        population_bins = [0, 1_000_000, 10_000_000, 50_000_000, 100_000_000, 10_000_000_000]
        population_labels = [
            "до 1 млн",
            "1-10 млн",
            "10-50 млн",
            "50-100 млн",
            "более 100 млн"
        ]

        df["population_group"] = pd.cut(
            df[population_col],
            bins=population_bins,
            labels=population_labels,
            include_lowest=True
        )

        grouped_by_population = df.groupby("population_group", observed=False).size().reset_index(name="count")

        print_table(
            "Группировка по населению:",
            grouped_by_population,
            ["population_group", "count"]
        )
    else:
        print("Группировка по населению пропущена: нет столбца population.")
        print()

    # Группировка по территории
    if area_col in df.columns:
        area_for_group = df[df[area_col] >= 0].copy()

        area_bins = [0, 1000, 10000, 100000, 1000000, 1000000000]
        area_labels = [
            "до 1 тыс",
            "1-10 тыс",
            "10-100 тыс",
            "100 тыс - 1 млн",
            "более 1 млн"
        ]

        area_for_group["area_group"] = pd.cut(
            area_for_group[area_col],
            bins=area_bins,
            labels=area_labels,
            include_lowest=True
        )

        grouped_by_area = area_for_group.groupby("area_group", observed=False).size().reset_index(name="count")

        print_table(
            "Группировка по территории:",
            grouped_by_area,
            ["area_group", "count"]
        )
    else:
        print("Группировка по территории пропущена: нет столбца area.")
        print()

    # Excel
    export_df = pd.DataFrame()
    export_df["Название"] = df[name_col]
    export_df["Столица"] = df["capital_name"]

    if population_col in df.columns:
        export_df["Население"] = df[population_col]
    else:
        export_df["Население"] = ""

    if area_col in df.columns:
        export_df["Территория"] = df[area_col]
    else:
        export_df["Территория"] = ""

    export_df["Валюта"] = df["currency_text"]
    export_df["Широта"] = df["latitude"]
    export_df["Долгота"] = df["longitude"]

    export_df.to_excel(EXCEL_PATH, index=False)

    print("Excel-файл сохранен в:")
    print(EXCEL_PATH)
    print()
