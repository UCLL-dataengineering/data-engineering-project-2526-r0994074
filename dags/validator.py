from datetime import datetime

import pandas as pd
import pyarrow as pa


class Validator:
    def __init__(
        self, mandatory=None, non_mandatory=None, target_year=2025, target_month=1
    ):
        self.mandatory = set(mandatory or [])
        self.non_mandatory = set(non_mandatory or [])
        self.errors = []
        self.target_year = target_year
        self.target_month = target_month
        self.column_aliases = {"Airport_fee": "airport_fee"}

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

    def check_columns(self, table):
        table_cols = set(table.column_names)

        missing_columns = (self.mandatory | self.non_mandatory) - table_cols
        if missing_columns:
            raise ValueError(f"[VALIDATOR] Missing columns: {missing_columns}")

    def check_missing(self, df):
        for col in self.mandatory:
            missing = df[col].isna().sum()
            if missing:
                self.errors.append(f"Column '{col}' has {missing} missing values.")

    def check_positive(self, df, col):
        negative_count = (df[col] < 0).sum()
        if negative_count:
            self.errors.append(f"Column '{col}' has {negative_count} negative values.")

    def between(self, df, col, min_val, max_val, inclusive=None):
        if inclusive in ["both", "left"]:
            cond_min = df[col] <= min_val
        else:
            cond_min = df[col] < min_val

        if inclusive in ["both", "right"]:
            cond_max = df[col] >= max_val
        else:
            cond_max = df[col] > max_val

        invalid_count = (cond_min | cond_max).sum()
        if invalid_count:
            self.errors.append(
                f"Column '{col}' has {invalid_count} values outside the range [{min_val}, {max_val}]."
            )

    def check_values(self, df, col, *valid_values):
        valid_set = list(set(valid_values))
        series = df[col].dropna()
        invalid_count = (~series.isin(valid_set)).sum()
        if invalid_count:
            self.errors.append(
                f"Column '{col}' has {invalid_count} values not in {valid_set}."
            )

    def check_date(
        self, df, pu_col="tpep_pickup_datetime", do_col="tpep_dropoff_datetime"
    ):
        pickup = pd.to_datetime(df[pu_col])
        dropoff = pd.to_datetime(df[do_col])

        invalid_count = (dropoff < pickup).sum()
        if invalid_count:
            self.errors.append(f"{invalid_count} rows have dropoff before pickup.")

        start_date = pd.Timestamp(datetime(self.target_year, self.target_month, 1))
        if self.target_month == 12:
            end_date = pd.Timestamp(datetime(self.target_year + 1, 1, 1))
        else:
            end_date = pd.Timestamp(
                datetime(self.target_year, self.target_month + 1, 1)
            )

        for col in [pu_col, do_col]:
            values = pd.to_datetime(df[col])
            before_count = (values < start_date).sum()
            after_count = (values >= end_date).sum()

            if before_count:
                self.errors.append(
                    f"Column '{col}' has {before_count} values before {start_date.to_pydatetime()}."
                )

            if after_count:
                self.errors.append(
                    f"Column '{col}' has {after_count} values on/after {end_date.to_pydatetime()}."
                )

    def output(self):
        if self.errors:
            print("[VALIDATOR] Issues found:")
            for error in self.errors:
                print("-- ", error)
        else:
            print("[VALIDATOR] No issues found.")


class TaxiValidator(Validator):
    numeric_cols = [
        "passenger_count",
        "trip_distance",
        "PULocationID",
        "DOLocationID",
        "payment_type",
        "fare_amount",
        "extra",
        "mta_tax",
        "tip_amount",
        "tolls_amount",
        "improvement_surcharge",
        "total_amount",
        "congestion_surcharge",
        "airport_fee",
        "cbd_congestion_fee",
    ]

    def validate(self, table):
        table = self.normalize_columns(table)
        self.check_columns(table)

        df = table.to_pandas()
        self.check_missing(df)

        for col in self.numeric_cols:
            if col in df.columns:
                self.check_positive(df, col)

        self.check_date(df)
        self.check_passengers(df)
        self.check_distance(df)
        self.check_payment(df)
        self.check_fare(df)
        self.check_extra(df)
        self.check_mta(df)
        self.check_tip(df)
        self.check_tolls(df)
        self.check_improvement(df)
        self.check_total(df)
        self.check_congestion(df)
        self.check_airport(df)
        self.check_cbd(df)

        self.output()
        return table

    def check_passengers(self, df, col="passenger_count"):
        self.check_values(df, col, 1, 2, 3, 4, 5, 6)

    def check_distance(self, df, col="trip_distance"):
        self.between(df, col, 0.0, 100.0, inclusive="left")

    def check_payment(self, df, col="payment_type"):
        self.check_values(df, col, 0, 1, 2, 3, 4, 5, 6)

    def check_fare(self, df, col="fare_amount"):
        self.between(df, col, 3.0, 500.0)

    def check_extra(self, df, col="extra"):
        self.between(df, col, 0.0, 5.0)

    def check_mta(self, df, col="mta_tax"):
        self.check_values(df, col, 0.5, 0.0)

    def check_tip(self, df, col="tip_amount"):
        self.between(df, col, 0.0, 100.0)

    def check_tolls(self, df, col="tolls_amount"):
        self.between(df, col, 0.0, 50.0)

    def check_improvement(self, df, col="improvement_surcharge"):
        self.check_values(df, col, 0.3, 0.0, 1.0)

    def check_total(self, df, col="total_amount"):
        fee_cols = [
            "fare_amount",
            "extra",
            "mta_tax",
            "tip_amount",
            "tolls_amount",
            "improvement_surcharge",
            "congestion_surcharge",
            "airport_fee",
            "cbd_congestion_fee",
        ]

        available_fee_cols = [
            col_name for col_name in fee_cols if col_name in df.columns
        ]
        calculated_total = df[available_fee_cols].fillna(0.0).sum(axis=1)
        actual_total = df[col].fillna(0.0)

        invalid_count = (calculated_total.sub(actual_total).abs() > 0.01).sum()
        if invalid_count:
            self.errors.append(
                f"Column '{col}' has {invalid_count} values that don't match the sum of components."
            )

    def check_congestion(self, df, col="congestion_surcharge"):
        if col in df.columns:
            self.check_values(df, col, 0.0, 2.50)

    def check_airport(self, df, col="airport_fee"):
        if col in df.columns:
            self.check_values(df, col, 0.0, 1.25)

    def check_cbd(self, df, col="cbd_congestion_fee"):
        if col in df.columns:
            self.check_values(df, col, 0.0, 0.75)
