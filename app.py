from __future__ import annotations

import json
from uuid import uuid4
from typing import Dict, List

import pandas as pd
import streamlit as st

from process_autopsy_analyzer.calculations import (
    apply_automation_impact,
    compute_step_metrics,
)
from process_autopsy_analyzer.demo_data import DEMO_DSL
from process_autopsy_analyzer.models import Config, Step
from process_autopsy_analyzer.parser import parse_dsl


st.set_page_config(page_title="Process Autopsy Analyzer", layout="wide")


st.title("Process Autopsy Analyzer")

if "dsl" not in st.session_state:
    st.session_state.dsl = DEMO_DSL
if "steps" not in st.session_state:
    st.session_state.steps: List[Step] = []
if "config" not in st.session_state:
    st.session_state.config = Config()


with st.sidebar:
    st.header("Config")
    default_hourly_rate = st.number_input(
        "Default hourly rate (Kč/h)", min_value=0.0, value=st.session_state.config.default_hourly_rate
    )
    weeks_per_year = st.number_input(
        "Weeks per year", min_value=1, step=1, value=st.session_state.config.weeks_per_year
    )
    st.caption("Role-specific rates")
    role_rate_df = pd.DataFrame(
        [
            {"role": role, "hourly_rate": rate}
            for role, rate in st.session_state.config.role_hourly_rates.items()
        ]
    )
    role_rate_df = st.data_editor(
        role_rate_df,
        num_rows="dynamic",
        column_config={
            "role": st.column_config.TextColumn(required=True),
            "hourly_rate": st.column_config.NumberColumn(min_value=0.0, required=True),
        },
        key="role_rate_editor",
    )

    role_rates: Dict[str, float] = {}
    for _, row in role_rate_df.iterrows():
        role = str(row.get("role", "")).strip()
        if not role:
            continue
        role_rates[role] = float(row.get("hourly_rate", 0.0))

    st.session_state.config = Config(
        weeks_per_year=int(weeks_per_year),
        role_hourly_rates=role_rates,
        default_hourly_rate=float(default_hourly_rate),
    )


input_tab, analysis_tab = st.tabs(["Input", "Analysis"])

with input_tab:
    st.subheader("Process DSL")
    st.caption(
        "Format: Název | role | time_min | freq_per_week | manual(0/1) | wait_min | error_rate%"
    )
    dsl_text = st.text_area("", value=st.session_state.dsl, height=200)
    st.session_state.dsl = dsl_text

    steps, errors = parse_dsl(dsl_text)
    if errors:
        st.error("\n".join(errors))
    else:
        st.success(f"Parsed {len(steps)} steps.")
    st.session_state.steps = steps

    st.subheader("Manual Editor")
    if steps:
        step_df = pd.DataFrame([step.__dict__ for step in steps])
    else:
        step_df = pd.DataFrame(
            columns=[
                "id",
                "name",
                "role",
                "time_min",
                "freq_per_week",
                "manual",
                "wait_min",
                "error_rate",
            ]
        )
    edited_df = st.data_editor(
        step_df,
        num_rows="dynamic",
        column_config={
            "manual": st.column_config.CheckboxColumn(default=False),
        },
        key="step_editor",
    )
    if st.button("Apply manual edits"):
        edited_steps: List[Step] = []
        for _, row in edited_df.iterrows():
            try:
                edited_steps.append(
                    Step(
                        id=str(row.get("id")) if row.get("id") else str(uuid4()),
                        name=str(row.get("name", "")).strip(),
                        role=str(row.get("role", "")).strip(),
                        time_min=float(row.get("time_min", 0.0)),
                        freq_per_week=float(row.get("freq_per_week", 0.0)),
                        manual=bool(row.get("manual", False)),
                        wait_min=float(row.get("wait_min", 0.0)),
                        error_rate=float(row.get("error_rate", 0.0)),
                    )
                )
            except (TypeError, ValueError):
                st.warning("Some rows had invalid data and were skipped.")
        st.session_state.steps = edited_steps
        st.session_state.dsl = "\n".join(
            [
                f"{s.name} | {s.role} | {s.time_min} | {s.freq_per_week} | {1 if s.manual else 0} | {s.wait_min} | {s.error_rate}"
                for s in edited_steps
            ]
        )

with analysis_tab:
    st.subheader("Step Analysis")
    config = st.session_state.config
    steps = st.session_state.steps
    if not steps:
        st.info("Add steps in the Input tab to see analysis.")
    else:
        metrics = compute_step_metrics(steps, config)
        metrics_df = pd.DataFrame(metrics)
        st.dataframe(
            metrics_df[
                [
                    "name",
                    "role",
                    "time_min",
                    "freq_per_week",
                    "manual",
                    "wait_min",
                    "error_rate",
                    "touch_week_min",
                    "wait_week_min",
                    "rework_week_min",
                    "cost_week",
                    "score",
                ]
            ]
        )

        st.subheader("Top 5")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Most expensive (weekly cost)**")
            st.dataframe(metrics_df.nlargest(5, "cost_week")[["name", "cost_week"]])
            st.markdown("**Highest wait (weekly minutes)**")
            st.dataframe(metrics_df.nlargest(5, "wait_week_min")[["name", "wait_week_min"]])
        with col2:
            st.markdown("**Highest rework (weekly minutes)**")
            st.dataframe(metrics_df.nlargest(5, "rework_week_min")[["name", "rework_week_min"]])
            st.markdown("**Best automation candidates (score)**")
            st.dataframe(metrics_df.nlargest(5, "score")[["name", "score"]])

        st.subheader("What-if automation impact")
        time_reduction_pct = st.slider("Time reduction (%)", 0, 90, 30)
        error_reduction_pct = st.slider("Error reduction (%)", 0, 90, 30)
        adjusted_steps = apply_automation_impact(
            steps,
            time_reduction=time_reduction_pct / 100,
            error_reduction=error_reduction_pct / 100,
        )
        adjusted_metrics = compute_step_metrics(adjusted_steps, config)
        adjusted_df = pd.DataFrame(adjusted_metrics)

        baseline_cost_week = metrics_df["cost_week"].sum()
        adjusted_cost_week = adjusted_df["cost_week"].sum()
        savings_week = baseline_cost_week - adjusted_cost_week
        savings_month = savings_week * 4.33
        savings_year = savings_week * config.weeks_per_year

        st.metric("Weekly savings (Kč)", f"{savings_week:,.0f}")
        st.metric("Monthly savings (Kč)", f"{savings_month:,.0f}")
        st.metric("Yearly savings (Kč)", f"{savings_year:,.0f}")

        st.subheader("Export")
        csv_data = metrics_df.to_csv(index=False).encode("utf-8")
        st.download_button("Download CSV", data=csv_data, file_name="steps.csv")

        export_payload = {
            "config": {
                "weeks_per_year": config.weeks_per_year,
                "role_hourly_rates": config.role_hourly_rates,
                "default_hourly_rate": config.default_hourly_rate,
            },
            "steps": [step.__dict__ for step in steps],
            "computed": metrics,
        }
        json_data = json.dumps(export_payload, ensure_ascii=False, indent=2).encode("utf-8")
        st.download_button("Download JSON", data=json_data, file_name="analysis.json")

        st.subheader("Import JSON")
        uploaded = st.file_uploader("Upload JSON", type=["json"])
        if uploaded is not None:
            try:
                payload = json.load(uploaded)
                config_data = payload.get("config", {})
                steps_data = payload.get("steps", [])
                st.session_state.config = Config(
                    weeks_per_year=int(config_data.get("weeks_per_year", 48)),
                    role_hourly_rates=dict(config_data.get("role_hourly_rates", {})),
                    default_hourly_rate=float(
                        config_data.get("default_hourly_rate", 500.0)
                    ),
                )
                imported_steps = []
                for step in steps_data:
                    imported_steps.append(
                        Step(
                            id=step.get("id") or str(uuid4()),
                            name=step.get("name", ""),
                            role=step.get("role", ""),
                            time_min=float(step.get("time_min", 0.0)),
                            freq_per_week=float(step.get("freq_per_week", 0.0)),
                            manual=bool(step.get("manual", False)),
                            wait_min=float(step.get("wait_min", 0.0)),
                            error_rate=float(step.get("error_rate", 0.0)),
                        )
                    )
                st.session_state.steps = imported_steps
                st.session_state.dsl = "\n".join(
                    [
                        f"{s.name} | {s.role} | {s.time_min} | {s.freq_per_week} | {1 if s.manual else 0} | {s.wait_min} | {s.error_rate}"
                        for s in imported_steps
                    ]
                )
                st.success("Import successful.")
            except (json.JSONDecodeError, TypeError, ValueError):
                st.error("Invalid JSON format.")
