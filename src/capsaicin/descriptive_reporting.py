"""Build the descriptive tables from adjudicated ratings and eligible model rows."""

import pandas as pd

from .contracts import read_wide


def load_cohort(path, config):
    """Keep stopping markers and missing ratings separate from numerical scores."""
    id_column = config["data"]["id_column"]
    minutes = config["data"]["expected_minutes"]
    cohort = pd.read_csv(
        path, usecols=[id_column, "Sex", "Age", "BMI"], dtype={id_column: str}
    )
    cohort[id_column] = cohort[id_column].str.strip()
    cohort = cohort.set_index(id_column, verify_integrity=True)
    if not cohort["Sex"].isin(config["sex_codes"].values()).all():
        raise ValueError("Unrecognized cohort sex code")
    for column in ("Age", "BMI"):
        cohort[column] = pd.to_numeric(cohort[column])

    records = pd.DataFrame(read_wide(path, config))
    ratings = records.pivot(
        index="subject_id", columns="time_min", values="vas"
    ).reindex(index=cohort.index, columns=minutes)
    markers = records.loc[records["status"].isin(("termination_E", "termination_T"))]
    first = markers.drop_duplicates("subject_id").set_index("subject_id")
    group = first["termination_code"].reindex(cohort.index)
    if not group.isna().equals(ratings.notna().all(axis=1)):
        raise ValueError(
            "Participants without a stopping code must have all scheduled ratings"
        )
    return cohort, ratings, group.fillna("Complete")


def describe(values, config):
    observed = values.dropna()
    quartiles = observed.quantile(
        config["quantile_probabilities"], interpolation=config["quantile_interpolation"]
    )
    return dict(n=len(observed), **dict(zip(("q1", "median", "q3"), quartiles)))


def early_ratings(ratings, group, config):
    """Use observed values at each actual minute and complete five-score means."""
    early = ratings[config["early_minutes"]]
    mean = early.mean(axis=1, skipna=False)
    measures = [(str(minute), early[minute]) for minute in early] + [("1-5 mean", mean)]
    table = []
    for name in ("E", "T", "Complete"):
        included = group.eq(name)
        for label, values in measures:
            table.append(
                dict(
                    group=name,
                    group_size=int(included.sum()),
                    rating=label,
                    **describe(values[included], config),
                )
            )
    return pd.DataFrame(table)


def peak_correlations(ratings, scores, config):
    """Relate retained component scores to maximum ratings on the same curves."""
    interval = config["fpca_minutes"]
    columns = config["fpca_score_columns"]
    complete = ratings[interval].dropna()
    if not scores.index.is_unique or set(scores.index) != set(complete.index):
        raise ValueError("FPCA scores must match the complete-interval participants")
    if not scores[columns].notna().all().all():
        raise ValueError("Missing retained FPCA component score")
    maximum = complete.max(axis=1)
    correlations = scores[columns].rank().corrwith(maximum.rank())
    return [
        dict(
            interval=f"complete_{interval[0]}_{interval[-1]}",
            k=k,
            metric="maximum_observed_score",
            spearman=float(correlations[column]),
            n_subjects=len(complete),
        )
        for k, column in enumerate(columns, start=1)
    ]


def model_memberships(rows, flow, minimum_blocks):
    """Use distinct eligible blocks for each target and check the published counts."""
    if rows.isna().any().any() or rows.duplicated().any():
        raise ValueError(
            "Eligible model rows must have unique, nonmissing target/person/block keys"
        )
    expected = (
        flow.loc[flow["modality"].isin(("ECG", "Hb"))]
        .dropna(subset=["final_people"])
        .set_index(["region", "metric"], verify_integrity=True)
    )
    members = {}
    for target, data in rows.groupby(["roi", "metric"], sort=True):
        counts = data.groupby("person_id")["block"].nunique()
        included = set(counts[counts.ge(minimum_blocks)].index)
        if target not in expected.index or (
            len(included),
            int(data["person_id"].isin(included).sum()),
        ) != (expected.at[target, "final_people"], expected.at[target, "final_blocks"]):
            raise ValueError(
                f"Eligible membership for {target} differs from the population flow"
            )
        members[target] = included
    if members.keys() != set(expected.index):
        raise ValueError("Eligible model targets differ from the population flow")
    return members


def physiology_inclusion(cohort, ratings, group, acq, hb, members, config):
    """Compare each recorded/model subset with its complement in the rating cohort."""
    ecg, rmssd = (members[tuple(target)] for target in config["ecg_targets"])
    detail = {target: ids for target, ids in members.items() if target[0] != "ECG"}
    union = set().union(*detail.values())
    left, superior = (members[tuple(target)] for target in config["left_hbr_targets"])
    if ecg != rmssd or left != superior or not ecg <= acq or not union <= hb:
        raise ValueError(
            "Final model memberships do not match the reviewed recording subsets"
        )
    comparisons = [
        ("Selected ACQ", acq),
        ("Final ECG", ecg),
        ("Selected Hb export", hb),
        ("Any final Hb model", union),
        ("Both left frontal HbR models", left & superior),
        *((" / ".join(target), ids) for target, ids in detail.items()),
    ]
    measures = {
        "age": cohort["Age"],
        "bmi": cohort["BMI"],
        "minute1": ratings[1],
        "early_mean": ratings[config["early_minutes"]].mean(axis=1, skipna=False),
    }
    female = cohort["Sex"].eq(config["sex_codes"]["female"])
    complete = group.eq("Complete")
    cohort_ids = set(cohort.index)
    table = []
    for sample, ids in comparisons:
        if not ids <= cohort_ids:
            raise ValueError(
                f"{sample} contains a participant outside the rating cohort"
            )
        included = cohort.index.isin(ids)
        for label, mask in (("Included", included), ("Excluded", ~included)):
            row = dict(
                sample=sample,
                status=label,
                n=int(mask.sum()),
                female=int(female[mask].sum()),
                complete20=int(complete[mask].sum()),
            )
            for field, values in measures.items():
                row.update(
                    {
                        f"{field}_{k}": v
                        for k, v in describe(values[mask], config).items()
                    }
                )
            table.append(row)
    return pd.DataFrame(table)
