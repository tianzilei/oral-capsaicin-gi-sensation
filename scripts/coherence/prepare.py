"""Build the 82 worksheet sections from the archived CSVs and their display rules."""

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "data" / "published" / "20261219"
groups = {
    "Frontal_Inf_Oper_R": "G01",
    "Frontal_Inf_Tri_L": "G02",
    "Frontal_Mid_L": "G03",
    "Frontal_Mid_R": "G04",
    "Frontal_Sup_L": "G05",
    "Frontal_Sup_Medial_L": "G06",
    "Frontal_Sup_R": "G07",
    "Postcentral_L": "G08",
    "Postcentral_R": "G09",
    "Precentral_L": "G10",
    "Precentral_R": "G11",
}
labels = {
    "female_fraction": "Female fraction",
    "BMI": "BMI (kg/m²)",
    "all215": "Enrolled",
    "GI206": "Complete ratings",
    "Hb135": "Imaging",
    "NoFile29": "No optical file",
    "GridFail42": "Grid failure",
    "HR103": "Imaging + HR",
    "all135": "All participants",
    "Hb135_ACQ104": "Imaging with ACQ",
    "HR_and_both": "Imaging + HR",
    "both_without_HR": "Imaging without HR",
    "rating10": "Complete ratings",
    "rating10_without_both": "Ratings only or incomplete optics",
    "HR_in_complete_GI_Hb": "HR within imaging",
    "Hb_in_complete_GI": "Imaging within ratings",
    "first": "Minute 1 rating",
    "mean10": "Mean rating, min 1–10",
    "observed20_fraction": "Observed at min 20, fraction",
    "second5_minus_first5": "Block change",
    "slope_per_min": "Slope per minute",
    "less_than_600s": "Under 600 s",
    "eligible_both": "Both signals eligible",
    "complete GI": "Complete ratings",
    "complete GI+Hb": "Imaging",
    "complete GI+Hb+HR": "Imaging + HR",
    "age_years": "Age (years)",
    "files": "Both source files",
    "1-10_ever": "Any, min 1–10",
    "rating": "Rating",
    "EGG_peak_cpm": "EGG peak (cycles/min)",
    "RR_RMSSD": "RR-RMSSD (ms)",
    "5to10": "Minute 10 − minute 5",
    "15to20": "Minute 20 − minute 15",
    "rho": "Spearman ρ",
    "rho_given_HR": "HR-adjusted ρ",
    "rho_difference": "Change in ρ",
    "both_rating_down_signal_up": "Rating down and signal up",
    "separate_by_chromophore": "Signal-specific sample",
    "both_chromophores": "Both optical signals",
    "both_plus_HR": "Both signals and HR",
    "first_eval_from_expStart": "First evaluation from start",
    "key_started_minus_eval_started": "Key onset − evaluation onset",
    "last_key_rt": "Last key RT",
    "eval_intervals": "Evaluation intervals",
    "serial_start_local": "Local serial start",
    "first_10_regular": "Regular first ten",
    "first_available": "First available",
    "original_same_person": "Original, same people",
    "original_same_channels": "Original, common channels",
    "first_task_same_channels": "Task, common channels",
    "paired_135": "Imaging",
    "HR_overlap_nonsingleton": "HR with same-month peers",
    "center": "Centered",
    "detrend": "Detrended",
    "diff": "First differences",
    "nonlinear": "Remainder (R)",
    "linear_minus_nonlinear": "L − R",
    "HbO_minus_HbR": "HbO − HbR",
    "direction_only": "Unit scaling",
    "Hb_linear_fraction": "Optical linear fraction",
    "GI_linear_fraction": "Rating linear fraction",
    "r_L": "r(L)",
    "r_R": "r(R)",
    "r_all": "All components, r",
    "r_L_minus_r_R": "Δr",
    "D_L-R": "D(L) − D(R)",
    "r_L-R": "Δr",
    "relative_to_month": "Relative to month",
    "top10pct_abs_GI_slope": "Top 10% |rating slope|",
    "top10pct_abs_Hb_slope": "Top 10% |optical slope|",
    "tau_a": "Kendall τa",
    "unit_minus_original": "Unit − original",
    "unit_rms": "Unit RMS",
    "delta": "Δr",
    "digitize_index_order": "Digitizer order",
    "legacy_nfri_input_order": "Original NFRI order",
    "False": "No",
    "True": "Yes",
    "shared layout candidate; not individual registration": "Shared template only",
    "others": "Mean of other ten",
    "difference": "Difference curve",
    "raw": "Raw",
    "partial_all": "Control all-group mean",
    "partial_other10": "Control other-ten mean",
    "contrast": "Deviation from mean",
    "unit": "Unit RMS",
    "cap": "Capped RMS",
    "regional_contrast": "Group contrasts",
    "person_within_month": "Participant within month",
    "month_within_group": "Month within sample",
    "matched0": "Common sample, 0 s",
    "matched10": "Common sample, +10 s",
    "all_11_ROI": "Equal group weights",
    "all_42_ROI_equal": "All 42, equal groups",
    "all_42_channel_equal": "All 42, equal channels",
    "90_on_95_sample": "90% on 95% subset",
    "95_coverage": "95% coverage",
    "mean_seconds_unusable": "Mean seconds unusable",
    "shift_common0_full": "Common sample, 0 s",
    "shift_common10_full": "Common sample, +10 s",
    "both_channels_95pct": "Both channels, 95%",
    "HR_complete": "HR subset",
    "HR_partial": "Adjusted for HR",
    "linear_gain_pp": "Linear gain (pp)",
    "remainder_gain_pp": "Remainder gain (pp)",
    "linear_minus_remainder_pp": "L − R (pp)",
    "gain_pct": "MSE reduction (%)",
    "diff_pp_common_T": "Difference, common T (pp)",
    "diff_pp_own": "Difference, own bases (pp)",
    "diff_MSE": "Difference in MSE reductions",
    "after_HR_pp_common_T": "After HR, common T (pp)",
    "(H-HO)-(T-O)": "(H → HO) − (T → O)",
    "H-HO": "H → HO",
    "T-HO": "T → HO",
    "T-O": "T → O",
    "T-H": "T → H",
    "O-HO": "O → HO",
}
keys = {
    "Hb": "Signal",
    "n": "n",
    "With HR": "Imaging + HR",
    "Ratings": "Complete ratings",
    "Hb_file": "Optical file",
    "Hb_present_incomplete": "Incomplete optical data",
    "acq_present_HR_incomplete": "Incomplete HR data",
    "metric": "Measure",
    "n_in": "Included, n",
    "n_out": "Excluded, n",
    "opposite_LOO": "Opposite to LOO mean",
    "n_opposite_LOO": "Opposite to LOO mean",
    "lo": "Lower 95%",
    "hi": "Upper 95%",
    "low": "Lower 95%",
    "high": "Upper 95%",
    "lower": "Lower 95%",
    "upper": "Upper 95%",
    "sd": "SD",
    "group_r": "Group r",
    "r": "r",
    "p": "p",
    "perm": "Permutations",
    "perms": "Permutations",
    "reps": "Permutations",
    "exceed": "Exceedances",
    "q_BY23": "BY q (23 tests)",
    "q_BY": "BY q",
    "BY": "BY q",
    "maxT": "MaxT p",
    "sim_sd": "Simulated SD",
    "Holm": "Holm p",
    "holm": "Holm p",
    "tau_a": "Kendall τa",
    "tau_weighted": "Weighted τa",
    "feature": "Feature",
    "GI": "Rating sign",
    "HR": "HR",
    "rho": "Spearman ρ",
    "B": "Draws",
    "D": "D",
    "unit_D": "Unit-scale D",
    "r_L": "r(L)",
    "r_R": "r(R)",
    "r_difference": "Δr",
    "rL": "r(L)",
    "rR": "r(R)",
    "rL_minus_rR": "Δr",
    "residual_r": "Residual r",
    "mode": "Transformation",
    "r_L_minus_r_R": "Δr",
    "delta": "D",
    "q1_s": "Q1 (s)",
    "q3_s": "Q3 (s)",
    "q25": "Q1",
    "q75": "Q3",
    "p25": "Q1",
    "p75": "Q3",
    "delta_min": "Minimum gap (s)",
    "delta_median": "Median gap (s)",
    "delta_max": "Maximum gap (s)",
    "task10": "≥10 tasks",
    "task_any": "Any task",
    "first10_ok": "Regular first ten",
    "first_match_0p1s": "First match ≤0.1 s",
    "relative_agreement_within2": "Relative match ≤2 s",
    "abbreviation_or_unique_unconfirmed": "Unconfirmed shorthand or unique match",
    "same_log_and_acq_within2": "Shared log and ACQ ≤2 s",
    "same_log_acq_within2_and_hb_relative10": "Shared log, ACQ ≤2 s and optical timing",
    "any_group_fails_with_full_time": "Any group fails with full duration",
    "eligible_n": "Eligible n",
    "n_ecg": "ECG channels",
    "n_egg": "EGG channels",
    "group_r_excl_constant": "Group r without constants",
    "E": "E",
    "T": "T",
    "r_L-R": "Δr",
    "GI_constant": "Constant ratings",
    "v3_low": "Lower 95%",
    "v3_high": "Upper 95%",
    "GI_norm": "Rating norm",
    "Hb_norm": "Optical norm",
    "Hb_energy_pct": "Optical energy (%)",
    "GI_energy_pct": "Rating energy (%)",
    "shift_median": "Median shift (s)",
    "shift_max": "Max shift (s)",
    "GI_tied_including_double": "Rating ties incl. double",
    "Hb_tied_including_double": "Optical ties incl. double",
    "pc": "PC",
    "relative_max_min": "Min of max gap (s)",
    "relative_max_median": "Median of max gap (s)",
    "relative_max_max": "Max of max gap (s)",
    "delta_change_vs_full": "Change in Δr",
    "full_delta": "Full Δr",
    "min_delta": "Minimum Δr",
    "max_delta": "Maximum Δr",
    "month_at_max_abs_change": "Month at max |change|",
    "rating_angle95": "Rating angle, P95 (°)",
    "signal_angle95": "Signal angle, P95 (°)",
    "analysis_region": "Original group label",
    "region": "Group",
    "largest_overlap_aal_label": "Largest AAL overlap",
    "current_label_is_max_overlap": "Labels agree",
    "legacy_row": "Original row",
    "digitize_row": "Digitizer row",
    "n_AAL_matching_rows": "Matching AAL rows",
    "midpoint_error_mm_candidate": "Candidate midpoint error (mm)",
    "digitizer_midpoint_gap_original_units": "Digitizer gap (native)",
    "legacy_x": "Original x",
    "legacy_y": "Original y",
    "legacy_z": "Original z",
    "max_AAL_weight_error": "Max AAL weight error",
    "abs_cos_to_mean": "|Cosine to mean|",
    "share_pct": "Share (%)",
    "spherical_ref_contrast_pct": "Spherical contrast (%)",
    "max_person_region_pct": "Largest participant × group (%)",
    "adjust_hr": "HR adjusted",
    "simlow": "Simultaneous lower",
    "simhigh": "Simultaneous upper",
    "joint_p": "Joint p",
    "p_max": "Max-statistic p",
    "n_exclude0": "Excluding zero, n",
    "k": "Tests",
    "legacy_low": "Lower 95%",
    "legacy_high": "Upper 95%",
    "MSE_reduction_pct": "MSE reduction (%)",
    "gain": "Step gain (%)",
    "gain_vs_time": "Gain vs time (%)",
    "absolute_error_pp": "Absolute error (pp)",
    "absolute_error_RMSE": "Absolute RMSE error",
    "spatial_infinite_lambda_folds": "Folds with spatial λ = ∞",
    "lambda_spatial": "Spatial λ",
    "persons_improved": "Participants improved",
    "pct_gain": "Step gain (%)",
    "pct_over_time": "Gain vs time (%)",
    "win_frac": "Fraction improved",
    "RMSE_delta_q25": "RMSE reduction Q1",
    "RMSE_delta_median": "RMSE reduction median",
    "RMSE_delta_q75": "RMSE reduction Q3",
    "null_q95": "Null P95 (%)",
    "control_HR": "HR controlled",
    "remove_linear": "Detrended",
    "global_signals": "Mean signals",
    "gain_pct": "Step gain (%)",
    "own": "Own",
    "other": "Other",
    "linear": "Linear (L)",
    "remainder": "Remainder (R)",
    "RV": "RV",
    "MSE": "MSE",
    "error_abs": "Absolute error",
    "spec": "Specification",
    "n_rise": "Increased, n",
    "qualified_all42": "All 42 qualified",
    "first": "Minute 1",
    "qualified_channels_q25": "Qualified Q1",
    "qualified_channels_q75": "Qualified Q3",
    "qualified_channels_median": "Qualified median",
    "observed20": "Observed at min 20",
    "minute1": "Minute 1",
    "minute10": "Minute 10",
    "average10": "Mean, min 1–10",
    "eligible_Hb_grid": "Eligible optics",
    "n1": "Group 1 n",
    "n2": "Group 2 n",
    "code_differs_from_person": "Recording and person codes differ",
    "PC1_pct": "PC1 (%)",
    "percent_total": "Total (%)",
    "percent_level": "Within level (%)",
    "percent": "Variance (%)",
    "mean_to_contrast_per_dim": "Mean / contrast per dimension",
    "mean_SS_per_dim": "Mean SS per dimension",
    "contrast_SS_per_dim": "Contrast SS per dimension",
    "emg_600s_finite_variable": "EMG finite and variable, 600 s",
    "first_task_min": "First task, min (s)",
    "first_task_max": "First task, max (s)",
    "first_task_q25": "First task, Q1 (s)",
    "first_task_q75": "First task, Q3 (s)",
    "first_task_median": "First task, median (s)",
    "last_key_rt": "Last key RT",
}
keys.update(
    {
        "consistent1": "Equal count and all within 0.1 s",
        "gap60": "60 ± 2 s",
        "gap120": "120 ± 2 s",
        "gap180": "180 ± 2 s",
        "complete10": "Complete, min 1–10",
        "acq_within2": "ACQ within 2 s",
        "n_down": "Down, n",
        "n_tie": "Ties, n",
        "n_up": "Up, n",
        "n_LOO_defined": "LOO defined, n",
        "valid_boot": "Valid draws",
        "boot_valid": "Valid draws",
        "permutation_sd": "Permutation SD",
        "offset_seconds": "Offset (s)",
        "offset_min": "Offset (min)",
        "baseline_rmse": "Time-only RMSE",
        "missing_Hb_file": "Missing optical file",
        "own_standardized_product": "Own standardized product",
        "GI_linear_fraction": "Rating linear fraction",
        "max_absolute_change": "Max absolute change",
        "GI": "Rating sign",
        "measurement": "Measure",
        "n_rise": "Increase, n",
        "qualified_all42": "All 42 qualified",
        "first_task_median": "Median first task (s)",
        "q1_s": "Q1 (s)",
        "sidecar": "Companion file",
        "shared_pct": "Shared (%)",
        "matched_digital_change": "Matched digital changes",
        "GI_tied_including_double": "Rating ties including double",
        "opposite_LOO": "Opposite to LOO mean",
        "weight": "Assignment",
    }
)


def heading(i, h):
    if i == 69 and h.startswith("ρ with"):
        return "Spearman " + h
    if i in (47, 48, 49, 50) and h == "r":
        return "Double-centered r"
    if i == 62 and h == "share_pct":
        return "Shared (%)"
    special = {
        (11, "low"): "Lower edge",
        (11, "high"): "Upper edge",
        (39, "Hb"): "Optical sign",
        (44, "delta"): "Δr",
        (52, "groupID"): "Group",
        (64, "maxT"): "Max statistic",
        (55, "original"): "Original (mm)",
        (55, "candidate"): "Candidate (mm)",
        (55, "pairID"): "Pair index",
        (74, "n"): "Month n",
        (73, "gain"): "T → O gain (%)",
        (32, "group"): "Group term",
        (32, "month"): "Month term",
        (32, "individual"): "Participant term",
        (17, "E_at_minute"): "E at minute",
        (17, "T_at_minute"): "T at minute",
        (52, "source"): "Source",
        (53, "distance_cor"): "Distance r",
        (18, "min_s"): "Minimum (s)",
        (18, "median_s"): "Median (s)",
        (18, "max_s"): "Maximum (s)",
        (22, "eval10"): "Ten evaluations",
        (20, "consistent1"): "Count and first match",
        (13, "available_change"): "Available change",
        (42, "pairs"): "Pairs",
        (4, "selection"): "Selection",
        (39, "GI"): "Rating sign",
        (82, "zero_spatial_folds"): "Folds without spatial terms",
    }
    if (i, h) in special:
        return special[i, h]
    if h in keys:
        return keys[h]
    if i == 72 and h.endswith(("_low", "_high")):
        return heading(i, h.rsplit("_", 1)[0]) + (
            " lower" if h.endswith("low") else " upper"
        )
    a = (
        h.replace("_", " ")
        .replace("rmse", "RMSE")
        .replace("emg", "EMG")
        .replace("acq", "ACQ")
        .replace("rt field", "RT field")
        .replace("rt filled", "RT filled")
        .replace("pct", "(%)")
        .replace("q25", "Q1")
        .replace("q75", "Q3")
    )
    return a[:1].upper() + a[1:]


def cell(i, h, x, rec):
    if x == "":
        return None
    if i in (1, 69) or (
        i == 52 and h in ("analysis_region", "largest_overlap_aal_label")
    ):
        return x
    if i == 17 and h == "minute":
        return labels.get(x, x)
    if i == 37 and h == "omit":
        return {"1+10": "1 and 10", "none": "None"}.get(x, x)
    if i in (72, 74, 79, 80, 81) and h in ("model", "previous"):
        return dict(
            time="T",
            HR="H",
            HbO="HO" if rec.get("sample_n", rec.get("n", "135")) == "103" else "O",
            both="HOR" if rec.get("sample_n", rec.get("n", "135")) == "103" else "OR",
            spatial="HORS"
            if rec.get("sample_n", rec.get("n", "135")) == "103"
            else "ORS",
        )[x]
    if i == 82 and x == "both":
        return "HbO and HbR"
    if i == 2 and x == "both":
        return "Imaging"
    if i == 2 and x == "rating10_without_both":
        return "Complete ratings, outside imaging"
    if i == 70 and h == "adjustment":
        return {
            "before": "Unadjusted",
            "after": "HR-adjusted",
            "change": "Paired change",
        }[x]
    if i == 13 and x == "HR":
        return "HR (beats/min)"
    if i == 54 and h == "region":
        return groups[x] + " · " + x
    if h == "region":
        return groups[x]
    if "__" in x:
        a, b = x.split("__")
        return a + " · " + groups[b]
    if x == "inf":
        return "∞"
    if x in labels:
        return labels[x]
    try:
        v = float(x)
        assert math.isfinite(v)
        return int(v) if v.is_integer() else v
    except ValueError:
        pass
    a = x.replace("_", " ").replace("0 or 10", "0 or 10").replace("95pct", "95%")
    return a[0].upper() + a[1:]


def sections():
    pages = json.loads((ROOT / "layout.json").read_text(encoding="utf-8"))
    for sh in pages:
        for s in sh["sections"]:
            i = s["i"]
            f = s["file"]
            if not f.isidentifier():
                raise ValueError(f"Invalid aggregate name {f}")
            with (ROOT / "aggregates" / (f + ".csv")).open(
                encoding="utf-8-sig", newline=""
            ) as stream:
                h, *data = csv.reader(stream)
            if len(data) != s["rows"] or any(len(row) != len(h) for row in data):
                raise ValueError(f"Unexpected row or column count in {f}")
            if i == 52:
                for row in data:
                    row.insert(1, groups[row[3]])
                h.insert(1, "groupID")
            if i == 55:
                for j, row in enumerate(data, 1):
                    row.insert(0, str(j))
                h.insert(0, "pairID")
            hdr = [heading(i, a) for a in h]
            assert len(set(hdr)) == len(hdr), (i, hdr)
            body = [
                [cell(i, a, x, dict(zip(h, r))) for a, x in zip(h, r)] for r in data
            ]
            if i == 72:
                h.insert(3, "interval_role")
                hdr.insert(3, "Interval use")
                for row, raw in zip(body, data):
                    row.insert(
                        3,
                        "Extended estimate"
                        if raw[2] in ("both", "spatial")
                        else "Audit only · see A1/B1",
                    )
            ty = []
            for a, col in zip(h, zip(*body)):
                vals = [v for v in col if isinstance(v, (int, float))]
                if not vals:
                    ty.append("@")
                elif a in (
                    "absolute_error",
                    "error_abs",
                    "absolute_error_RMSE",
                    "absolute_error_pp",
                    "max_AAL_weight_error",
                    "max_weight_gap",
                ):
                    ty.append("0.00E+00")
                elif a in (
                    "p",
                    "BY",
                    "q_BY",
                    "q_BY23",
                    "Holm",
                    "holm",
                    "maxT",
                    "joint_p",
                    "p_max",
                ):
                    ty.append("0.00000")
                elif all(isinstance(v, int) for v in vals):
                    ty.append("#,##0" if max(vals) >= 1000 else "0")
                elif min([abs(v) for v in vals if v] + [1]) < 0.000005:
                    ty.append("0.00E+00")
                else:
                    ty.append(
                        "0.00000"
                        if i in [13, 15, 16, 10, 71, 62, 18, 46, 47, 48, 49, 50, 51]
                        else "0.0000"
                    )
            s.update(file=f, header=hdr, body=body, types=ty)
    return pages
