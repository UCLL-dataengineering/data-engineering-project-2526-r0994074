import numpy as np
import pandas as pd
import pyarrow as pa


class TaxiProcessor:
    def __init__(self, mandatory):
        self.mandatory = mandatory
        self.cols_to_drop = ["VendorID", "store_and_fwd_flag", "RatecodeID"]
        self.column_aliases = {"Airport_fee": "airport_fee"}

    def process(self, table):
        table = self.normalize_columns(table)
        df = table.to_pandas()
        df = self.drop_missing(df)
        df = self.add_columns(df)
        df = self.drop_cols(df)
        return pa.Table.from_pandas(df, preserve_index=False)

    def normalize_columns(self, table):
        rename_map = {
            source: target
            for source, target in self.column_aliases.items()
            if source in table.column_names and target not in table.column_names
        }

        if rename_map:
            table = table.rename_columns(
                [rename_map.get(col, col) for col in table.column_names]
            )

        return table

    def drop_missing(self, df):
        return df.loc[df[self.mandatory].notna().all(axis=1)].copy()

    def add_columns(self, df):
        pickup = pd.to_datetime(df["tpep_pickup_datetime"])
        dropoff = pd.to_datetime(df["tpep_dropoff_datetime"])

        trip_duration_minutes = (dropoff - pickup).dt.total_seconds() / 60.0
        trip_distance = df["trip_distance"]
        total_amount = df["total_amount"]

        df["trip_duration_minutes"] = trip_duration_minutes
        df["average_speed_mph"] = np.where(
            trip_duration_minutes > 0,
            trip_distance / (trip_duration_minutes / 60.0),
            np.nan,
        )
        df["pickup_year"] = pickup.dt.year
        df["pickup_month"] = pickup.dt.month
        df["revenue_per_mile"] = np.where(
            trip_distance > 0,
            total_amount / trip_distance,
            np.nan,
        )

        df["trip_distance_category"] = np.select(
            [trip_distance < 2.0, trip_distance.between(2.0, 10.0, inclusive="both")],
            ["Short", "Medium"],
            default="Long",
        )

        fare_amount = df["fare_amount"]
        df["fare_category"] = np.select(
            [fare_amount < 20.0, fare_amount.between(20.0, 50.0, inclusive="both")],
            ["Low", "Medium"],
            default="High",
        )

        pickup_hour = pickup.dt.hour
        df["trip_time_of_day"] = np.select(
            [
                pickup_hour < 6,
                pickup_hour.between(6, 11, inclusive="both"),
                pickup_hour.between(12, 17, inclusive="both"),
            ],
            ["Night", "Morning", "Afternoon"],
            default="Evening",
        )

        return df

    def drop_cols(self, df):
        return df.drop(columns=self.cols_to_drop, errors="ignore")
