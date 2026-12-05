"""Load the clean collision table, split it by time and build the base features."""
import numpy as np
import pandas as pd

from . import config as C

TYPE_ORDER = None  # filled on first load so every split uses the same columns

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def load(path=C.DATA_FILE):
    """Collisions with a severity label, excluding months the feed marks as incomplete."""
    df = pd.read_csv(path, low_memory=False)
    df = df[df["severity"].notna() & ~df["incomplete_month"]].copy()
    df["datetime"] = pd.to_datetime(df["datetime"])
    df["is_serious"] = df["is_serious"].astype(int)
    df["dow"] = df["day_of_week"].map({d: i for i, d in enumerate(DAYS)})
    return df.reset_index(drop=True)


def split(df):
    train = df[df["year"].isin(C.TRAIN_YEARS)].reset_index(drop=True)
    test = df[df["year"].isin(C.TEST_YEARS)].reset_index(drop=True)
    return train, test


def grid_density(train, frame):
    """log(1 + training collisions per year) in the record's 500 m grid cell. Uses training data only."""
    n_years = train["year"].nunique()
    counts = train["grid_500m"].value_counts() / n_years
    return np.log1p(frame["grid_500m"].map(counts).fillna(0).to_numpy())


def base_features(train, frame):
    """Numeric feature matrix known at the time a collision is reported."""
    types = sorted(train["collision_type"].unique())
    X = pd.DataFrame(index=frame.index)
    for t in types:
        X["type=" + t] = (frame["collision_type"] == t).astype(int)
    # cyclic encodings so 23:00 is close to 00:00 and December close to January
    X["hour_sin"] = np.sin(2 * np.pi * frame["hour"] / 24)
    X["hour_cos"] = np.cos(2 * np.pi * frame["hour"] / 24)
    X["month_sin"] = np.sin(2 * np.pi * frame["month"] / 12)
    X["month_cos"] = np.cos(2 * np.pi * frame["month"] / 12)
    X["dow"] = frame["dow"]
    X["is_weekend"] = frame["is_weekend"].astype(int)
    X["is_rush_hour"] = frame["is_rush_hour"].astype(int)
    X["is_summer"] = (frame["season"] == "Summer").astype(int)
    X["covid_period"] = frame["covid_period"].astype(int)
    X["in_hatta"] = frame["in_hatta"].astype(int)
    X["grid_density"] = grid_density(train, frame)
    return X


def categorical_features(train, frame, extra=None):
    """Integer-coded categorical version of the same information, for Categorical Naive Bayes."""
    types = sorted(train["collision_type"].unique())
    X = pd.DataFrame(index=frame.index)
    X["collision_type"] = frame["collision_type"].map({t: i for i, t in enumerate(types)}).fillna(len(types)).astype(int)
    X["hour"] = frame["hour"]
    X["dow"] = frame["dow"]
    X["month"] = frame["month"] - 1
    X["is_weekend"] = frame["is_weekend"].astype(int)
    X["is_rush_hour"] = frame["is_rush_hour"].astype(int)
    X["covid_period"] = frame["covid_period"].astype(int)
    dens = grid_density(train, frame)
    edges = np.quantile(grid_density(train, train), np.linspace(0, 1, 11)[1:-1])
    X["density_decile"] = np.digitize(dens, np.unique(edges))
    return X
