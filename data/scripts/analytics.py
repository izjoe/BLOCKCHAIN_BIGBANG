#!/usr/bin/env python3
"""Data Analytics, CSV Export, and 300-DPI Chart Generator for Core v3.0.1-level2.

Strictly computes SKU shortage statistics from Core S01-S20 (20 scenarios, 80 txs),
presents Boundary Case S21 (1 scenario, 6 txs, PartialShortage) separately, notes the
50% shortage rate as a balanced synthetic test design, and integrates TV2's synced
Ape gas measurements from `shared/ape_gas_results.json`.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import statistics
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

# Ensure matplotlib uses a writable config/cache directory if needed
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "bigbang_mpl"))


def _shortage_bucket(shipped: int, initial_shortage: int) -> str:
    if initial_shortage == 0:
        return "0% (Complete)"
    pct = 100.0 * initial_shortage / shipped
    if pct <= 1.0:
        return "(0% - 1%] (Marginal)"
    if pct <= 10.0:
        return "(1% - 10%] (Low)"
    if pct <= 20.0:
        return "(10% - 20%] (Moderate)"
    if pct >= 100.0:
        return "100% (Zero Receipt)"
    return "(20% - 100%) (High)"


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def compute_and_export(
    fixture_dir: Path,
    shared_dir: Path,
    reports_dir: Path,
    output_dir: Path,
    skip_charts: bool = False,
) -> dict[str, Any]:
    core_data = json.loads((fixture_dir / "scenarios_v1_core.json").read_text(encoding="utf-8"))
    all_data = json.loads((fixture_dir / "scenarios.json").read_text(encoding="utf-8"))
    gas_data = json.loads((shared_dir / "ape_gas_results.json").read_text(encoding="utf-8"))

    ape_report_path = reports_dir / "ape_test_report.json"
    ape_report = json.loads(ape_report_path.read_text(encoding="utf-8")) if ape_report_path.exists() else None

    units_by_sku = {item["sku"]: item["unit"] for item in all_data["skuCatalog"]}
    core_scenarios = core_data["scenarios"]
    s21 = next(s for s in all_data["scenarios"] if s["scenarioId"] == "S21")

    # 1. Export scenarios_core_summary.csv (S01-S20 ONLY)
    core_rows = []
    for s in core_scenarios:
        q = s["quantities"]
        core_rows.append(
            {
                "Scenario_ID": s["scenarioId"],
                "Scope_Tier": s["scopeTier"],
                "Category": s["category"],
                "Workflow_Path": s["path"],
                "Item_Code": s["itemCode"],
                "Unit": units_by_sku[s["itemCode"]],
                "Shipped_Qty": q["shippedQty"],
                "Received_R1_Qty": q["receivedQty"],
                "Initial_Shortage_Qty": q["initialShortageQty"],
                "Initial_Shortage_Pct": round(100.0 * q["initialShortageQty"] / q["shippedQty"], 2),
                "Proposed_Repl_Qty": q["proposedReplacementQty"],
                "Dispatched_Repl_Qty": q["dispatchedReplacementQty"],
                "Confirmed_Repl_Qty": q["confirmedReplacementQty"],
                "Cumulative_Qty": q["finalCumulativeReceived"],
                "Remaining_Shortage": q["remainingShortageQty"],
                "Rounds": s["rounds"],
                "Call_Count": s["callCount"],
                "Final_Status": s["expectedOutcome"]["finalStatus"],
                "Delivery_ID_Keccak256": s["deliveryId"],
                "Demo_Tag": s["demoTag"] or "",
            }
        )
    _write_csv(
        output_dir / "scenarios_core_summary.csv",
        list(core_rows[0].keys()),
        core_rows,
    )

    # 2. Export boundary_s21_summary.csv (S21 SEPARATE)
    q21 = s21["quantities"]
    s21_row = {
        "Scenario_ID": s21["scenarioId"],
        "Scope_Tier": s21["scopeTier"],
        "Category": s21["category"],
        "Workflow_Path": s21["path"],
        "Item_Code": s21["itemCode"],
        "Unit": units_by_sku[s21["itemCode"]],
        "Shipped_Qty": q21["shippedQty"],
        "Received_R1_Qty": q21["receivedQty"],
        "Initial_Shortage_Qty": q21["initialShortageQty"],
        "Initial_Shortage_Pct": round(100.0 * q21["initialShortageQty"] / q21["shippedQty"], 2),
        "Proposed_Repl_Qty": q21["proposedReplacementQty"],
        "Dispatched_Repl_Qty": q21["dispatchedReplacementQty"],
        "Confirmed_Repl_Qty": q21["confirmedReplacementQty"],
        "Cumulative_Qty": q21["finalCumulativeReceived"],
        "Remaining_Shortage": q21["remainingShortageQty"],
        "Rounds": s21["rounds"],
        "Call_Count": s21["callCount"],
        "Final_Status": s21["expectedOutcome"]["finalStatus"],
        "Delivery_ID_Keccak256": s21["deliveryId"],
        "Demo_Tag": s21["demoTag"] or "",
    }
    _write_csv(output_dir / "boundary_s21_summary.csv", list(s21_row.keys()), [s21_row])

    # 3. Compute & export SKU shortage summary strictly from Core S01-S20
    sku_agg: dict[str, dict[str, int]] = defaultdict(
        lambda: {
            "totalOrders": 0,
            "completeOrders": 0,
            "shortageOrders": 0,
            "totalShipped": 0,
            "totalReceivedR1": 0,
            "totalInitialShortage": 0,
            "totalConfirmedReplacement": 0,
            "unresolvedDeficit": 0,
        }
    )
    bucket_order = [
        "0% (Complete)",
        "(0% - 1%] (Marginal)",
        "(1% - 10%] (Low)",
        "(10% - 20%] (Moderate)",
        "100% (Zero Receipt)",
    ]
    bucket_counts = {b: 0 for b in bucket_order}

    for s in core_scenarios:
        q = s["quantities"]
        sku = s["itemCode"]
        st = sku_agg[sku]
        st["totalOrders"] += 1
        if q["initialShortageQty"] == 0:
            st["completeOrders"] += 1
        else:
            st["shortageOrders"] += 1
        st["totalShipped"] += q["shippedQty"]
        st["totalReceivedR1"] += q["receivedQty"]
        st["totalInitialShortage"] += q["initialShortageQty"]
        st["totalConfirmedReplacement"] += q["confirmedReplacementQty"]
        st["unresolvedDeficit"] += q["remainingShortageQty"]

        b = _shortage_bucket(q["shippedQty"], q["initialShortageQty"])
        bucket_counts[b] = bucket_counts.get(b, 0) + 1

    sku_stats = []
    sku_csv_rows = []
    for sku in sorted(sku_agg):
        st = sku_agg[sku]
        unit = units_by_sku[sku]
        init_pct = round(100.0 * st["totalInitialShortage"] / st["totalShipped"], 2)
        shortage_order_pct = round(100.0 * st["shortageOrders"] / st["totalOrders"], 2)
        entry = {
            "sku": sku,
            "unit": unit,
            "totalOrders": st["totalOrders"],
            "completeOrders": st["completeOrders"],
            "shortageOrders": st["shortageOrders"],
            "shortageOrderRatePct": shortage_order_pct,
            "totalShipped": st["totalShipped"],
            "totalReceivedR1": st["totalReceivedR1"],
            "totalInitialShortage": st["totalInitialShortage"],
            "initialShortagePct": init_pct,
            "totalConfirmedReplacement": st["totalConfirmedReplacement"],
            "unresolvedDeficit": st["unresolvedDeficit"],
        }
        sku_stats.append(entry)
        sku_csv_rows.append(
            {
                "SKU": sku,
                "Unit": unit,
                "Total_Orders": st["totalOrders"],
                "Complete_Orders": st["completeOrders"],
                "Shortage_Orders": st["shortageOrders"],
                "Shortage_Order_Rate_Pct": shortage_order_pct,
                "Total_Shipped": st["totalShipped"],
                "Total_Received_R1": st["totalReceivedR1"],
                "Initial_Shortage_Qty": st["totalInitialShortage"],
                "Initial_Shortage_Pct": init_pct,
                "Confirmed_Replacement_Qty": st["totalConfirmedReplacement"],
                "Unresolved_Deficit": st["unresolvedDeficit"],
            }
        )
    _write_csv(output_dir / "sku_shortage_summary_core.csv", list(sku_csv_rows[0].keys()), sku_csv_rows)

    # 4. Compute unit-grouped totals (per agent.md: only aggregate quantities sharing the same unit)
    unit_agg: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"skus": [], "orders": 0, "shortageOrders": 0, "shipped": 0, "receivedR1": 0, "initialShortage": 0}
    )
    for item in sku_stats:
        u = unit_agg[item["unit"]]
        u["skus"].append(item["sku"])
        u["orders"] += item["totalOrders"]
        u["shortageOrders"] += item["shortageOrders"]
        u["shipped"] += item["totalShipped"]
        u["receivedR1"] += item["totalReceivedR1"]
        u["initialShortage"] += item["totalInitialShortage"]

    unit_rows = []
    unit_subtotals = []
    for unit in sorted(unit_agg):
        u = unit_agg[unit]
        pct = round(100.0 * u["initialShortage"] / u["shipped"], 2)
        rec = {
            "unit": unit,
            "skuCount": len(u["skus"]),
            "skus": u["skus"],
            "orders": u["orders"],
            "shortageOrders": u["shortageOrders"],
            "totalShipped": u["shipped"],
            "totalReceivedR1": u["receivedR1"],
            "totalInitialShortage": u["initialShortage"],
            "initialShortagePct": pct,
        }
        unit_subtotals.append(rec)
        unit_rows.append(
            {
                "Unit": unit,
                "SKU_Count": len(u["skus"]),
                "SKUs": ";".join(u["skus"]),
                "Orders": u["orders"],
                "Shortage_Orders": u["shortageOrders"],
                "Total_Shipped": u["shipped"],
                "Total_Received_R1": u["receivedR1"],
                "Initial_Shortage_Qty": u["initialShortage"],
                "Initial_Shortage_Pct": pct,
            }
        )
    _write_csv(output_dir / "unit_totals_core.csv", list(unit_rows[0].keys()), unit_rows)

    # 5. Export path_gas_comparison.csv from shared/ape_gas_results.json
    avg_fn = gas_data["averageGasPerFunction"]
    core_gas = gas_data["coreSummary"]
    s21_gas = gas_data["boundaryS21"]
    s21_step_map = {step["functionName"]: step["gasUsed"] for step in s21_gas["perStepGas"]}

    path_b_exact_mean = core_gas["pathBAvgWorkflowGas"]
    path_a_exact_mean = core_gas["pathAAvgWorkflowGas"]
    if ape_report:
        pa_totals = [s["totalGasUsed"] for s in ape_report["scenarios"] if s["path"] == "Path A"]
        pb_totals = [s["totalGasUsed"] for s in ape_report["scenarios"] if s["path"] == "Path B"]
        path_a_exact_mean = round(statistics.mean(pa_totals))
        path_b_exact_mean = round(statistics.mean(pb_totals))

    gas_rows = [
        {
            "Workflow_Group": "Core Path A (Complete Delivery)",
            "Scope": "Core S01-S10",
            "Scenario_Count": core_gas["pathAScenarios"],
            "Tx_Per_Scenario": gas_data["pathA_expectedTxCount"],
            "Total_Txs": core_gas["pathATransactions"],
            "Final_Status": "Closed",
            "Avg_Workflow_Gas_JSON": core_gas["pathAAvgWorkflowGas"],
            "Exact_Scenario_Mean_Gas": path_a_exact_mean,
            "createDeliveryWithSig_Gas": avg_fn["Path A"]["createDeliveryWithSig"],
            "confirmReceiptWithSig_Gas": avg_fn["Path A"]["confirmReceiptWithSig"],
            "proposeReplacement_Gas": "",
            "acceptReplacement_Gas": "",
            "dispatchReplacementWithSig_Gas": "",
            "confirmReplacementReceiptWithSig_Gas": "",
        },
        {
            "Workflow_Group": "Core Path B (Full Replacement)",
            "Scope": "Core S11-S20",
            "Scenario_Count": core_gas["pathBScenarios"],
            "Tx_Per_Scenario": gas_data["pathB_expectedTxCount"],
            "Total_Txs": core_gas["pathBTransactions"],
            "Final_Status": "Closed",
            "Avg_Workflow_Gas_JSON": core_gas["pathBAvgWorkflowGas"],
            "Exact_Scenario_Mean_Gas": path_b_exact_mean,
            "createDeliveryWithSig_Gas": avg_fn["Path B"]["createDeliveryWithSig"],
            "confirmReceiptWithSig_Gas": avg_fn["Path B"]["confirmReceiptWithSig"],
            "proposeReplacement_Gas": avg_fn["Path B"]["proposeReplacement"],
            "acceptReplacement_Gas": avg_fn["Path B"]["acceptReplacement"],
            "dispatchReplacementWithSig_Gas": avg_fn["Path B"]["dispatchReplacementWithSig"],
            "confirmReplacementReceiptWithSig_Gas": avg_fn["Path B"]["confirmReplacementReceiptWithSig"],
        },
        {
            "Workflow_Group": "Boundary S21 (Partial Shortage - Separate)",
            "Scope": "Boundary S21",
            "Scenario_Count": 1,
            "Tx_Per_Scenario": s21_gas["txCount"],
            "Total_Txs": s21_gas["txCount"],
            "Final_Status": s21_gas["finalStatus"],
            "Avg_Workflow_Gas_JSON": s21_gas["totalWorkflowGas"],
            "Exact_Scenario_Mean_Gas": s21_gas["totalWorkflowGas"],
            "createDeliveryWithSig_Gas": s21_step_map["createDeliveryWithSig"],
            "confirmReceiptWithSig_Gas": s21_step_map["confirmReceiptWithSig"],
            "proposeReplacement_Gas": s21_step_map["proposeReplacement"],
            "acceptReplacement_Gas": s21_step_map["acceptReplacement"],
            "dispatchReplacementWithSig_Gas": s21_step_map["dispatchReplacementWithSig"],
            "confirmReplacementReceiptWithSig_Gas": s21_step_map["confirmReplacementReceiptWithSig"],
        },
    ]
    _write_csv(output_dir / "path_gas_comparison.csv", list(gas_rows[0].keys()), gas_rows)

    # 6. Export analytics_summary.json
    summary = {
        "datasetVersion": core_data["version"],
        "seed": core_data["seed"],
        "syntheticDesignNote": (
            "In Core v3.0.1 (S01-S20), the 50% shortage rate (10/20 scenarios) is a deliberately "
            "balanced synthetic test design to evaluate Path A and Path B symmetrically, not an "
            "observed industrial defect rate."
        ),
        "coreScope": "S01-S20 (20 scenarios, 80 transactions; S21 presented separately)",
        "coreSummary": {
            "totalScenarios": len(core_scenarios),
            "completeScenarios": 10,
            "shortageScenarios": 10,
            "shortageScenarioRatePct": 50.0,
            "totalTransactions": core_gas["totalTransactions"],
            "pathATransactions": core_gas["pathATransactions"],
            "pathBTransactions": core_gas["pathBTransactions"],
            "shortageBucketCounts": bucket_counts,
            "skuStatistics": sku_stats,
            "unitSubtotals": unit_subtotals,
        },
        "boundaryS21Separate": {
            "scenarioId": "S21",
            "itemCode": s21["itemCode"],
            "unit": units_by_sku[s21["itemCode"]],
            "shippedQty": q21["shippedQty"],
            "receivedR1Qty": q21["receivedQty"],
            "initialShortageQty": q21["initialShortageQty"],
            "proposedReplacementQty": q21["proposedReplacementQty"],
            "dispatchedReplacementQty": q21["dispatchedReplacementQty"],
            "confirmedReplacementQty": q21["confirmedReplacementQty"],
            "remainingShortage": q21["remainingShortageQty"],
            "txCount": s21_gas["txCount"],
            "finalStatus": s21_gas["finalStatus"],
            "totalWorkflowGas": s21_gas["totalWorkflowGas"],
        },
        "apeGasResults": gas_data,
        "exactReportGasStats": {
            "pathAWorkflowGasMean": path_a_exact_mean,
            "pathBWorkflowGasMean": path_b_exact_mean,
            "note": "shared/ape_gas_results.json records sum of rounded per-fn Path B averages (764618); ape_test_report.json scenario mean is 764617.",
        },
    }
    (output_dir / "analytics_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    if not skip_charts:
        _render_charts(core_scenarios, s21, sku_stats, bucket_counts, gas_data, output_dir / "charts")

    return summary


def _render_charts(
    core_scenarios: list[dict[str, Any]],
    s21: dict[str, Any],
    sku_stats: list[dict[str, Any]],
    bucket_counts: dict[str, int],
    gas_data: dict[str, Any],
    charts_dir: Path,
) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print(
            "WARNING: matplotlib not installed in current Python interpreter; "
            "CSVs and analytics_summary.json were exported, skipping PNG chart rendering."
        )
        return

    charts_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "axes.labelweight": "bold",
        }
    )

    # Chart 1: shortage_by_sku.png (STRICTLY Core S01-S20)
    fig, ax = plt.subplots(figsize=(11.5, 6.2), dpi=300)
    ordered = sorted(sku_stats, key=lambda x: x["sku"])
    labels = [f"{r['sku']} ({r['unit']}, {r['shortageOrders']}/{r['totalOrders']} thiếu)" for r in ordered]
    shipped = [r["totalShipped"] for r in ordered]
    shortages = [r["totalInitialShortage"] for r in ordered]
    y_pos = list(range(len(ordered)))

    ax.barh(y_pos, shipped, color="#7ec0ee", edgecolor="#1e5fa8", height=0.62, label="Total Shipped Quantity")
    ax.barh(y_pos, shortages, color="#ef4444", edgecolor="#991b1b", height=0.62, label="Initial Shortage Quantity")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels)
    ax.set_xlim(0, max(shipped) * 1.42)
    ax.grid(axis="x", linestyle="--", alpha=0.5)
    ax.set_xlabel("Quantity (per SKU unit; heterogeneous units not summed)")
    ax.set_title("Core v3.0.1 (S01–S20): Shipped Volume & Initial Shortage by SKU")

    for i, r in enumerate(ordered):
        if r["totalInitialShortage"] > 0:
            txt = f"Thiếu {r['totalInitialShortage']}/{r['totalShipped']} {r['unit']} ({r['initialShortagePct']}%)"
            color = "#b91c1c"
        else:
            txt = f"Đủ {r['totalShipped']} {r['unit']}"
            color = "#15803d"
        ax.text(r["totalShipped"] + 25, i, txt, va="center", fontsize=8.8, fontweight="bold", color=color)

    ax.legend(loc="lower right")
    fig.text(
        0.5,
        0.01,
        "Note: Strictly Core S01–S20 (N=20, 10 shortage / 10 complete = 50% balanced synthetic test design). Boundary S21 is presented separately.",
        ha="center",
        fontsize=8.5,
        style="italic",
        color="#374151",
    )
    plt.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(charts_dir / "shortage_by_sku.png", dpi=300)
    plt.close(fig)

    # Chart 2: discrepancy_rate_distribution.png (Core S01-S20, N=20)
    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=300)
    buckets = list(bucket_counts.keys())
    counts = [bucket_counts[b] for b in buckets]
    short_labels = [
        "0%\n(Complete)",
        "(0% - 1%]\n(Marginal)",
        "(1% - 10%]\n(Low)",
        "(10% - 20%]\n(Moderate)",
        "100%\n(Zero Receipt)",
    ]
    colors = ["#2e7d32", "#1e88e5", "#0288d1", "#fb8c00", "#c62828"]
    bars = ax.bar(range(len(buckets)), counts, width=0.54, color=colors, edgecolor="#1f2937")
    ax.set_xticks(range(len(buckets)))
    ax.set_xticklabels(short_labels)
    ax.set_ylim(0, max(counts) + 2.5)
    ax.set_ylabel("Number of Scenarios (Core N = 20)")
    ax.set_xlabel("Initial Shortage Rate Interval (% of Shipped Quantity)")
    ax.set_title("Core v3.0.1 (S01–S20): Initial Delivery Shortage Rate Distribution")
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    for bar, cnt in zip(bars, counts):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            cnt + 0.25,
            f"{cnt} ca ({cnt * 5}%)",
            ha="center",
            va="bottom",
            fontweight="bold",
            fontsize=9.5,
        )
    fig.text(
        0.5,
        0.01,
        "50% Complete (10/20) vs 50% Shortage (10/20) is an intentional balanced synthetic test design. Boundary S21 (5% R1, 2% unresolved) excluded from Core.",
        ha="center",
        fontsize=8.3,
        style="italic",
        color="#374151",
    )
    plt.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(charts_dir / "discrepancy_rate_distribution.png", dpi=300)
    plt.close(fig)

    # Chart 3: shortage_and_replacement_burden.png (Core S11-S20 left, Boundary S21 separate right)
    shortage_core = [s for s in core_scenarios if s["quantities"]["initialShortageQty"] > 0]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.4), dpi=300, gridspec_kw={"width_ratios": [4.2, 1.3]})

    x1 = list(range(len(shortage_core)))
    r1_vals = [s["quantities"]["receivedQty"] for s in shortage_core]
    rep_vals = [s["quantities"]["confirmedReplacementQty"] for s in shortage_core]
    rem_vals = [s["quantities"]["remainingShortageQty"] for s in shortage_core]

    ax1.bar(x1, r1_vals, width=0.55, color="#3b9ae1", label="Round 1 Received (receivedQty)")
    ax1.bar(x1, rep_vals, bottom=r1_vals, width=0.55, color="#66bb6a", label="Confirmed Replacement (confirmedReplacementQty)")
    ax1.bar(
        x1,
        rem_vals,
        bottom=[a + b for a, b in zip(r1_vals, rep_vals)],
        width=0.55,
        color="#ef5350",
        label="Unresolved Deficit (remainingShortage)",
    )
    ax1.set_xticks(x1)
    ax1.set_xticklabels([s["scenarioId"] for s in shortage_core])
    ax1.set_ylim(0, 580)
    ax1.set_ylabel("Item Units (per scenario SKU)")
    ax1.set_xlabel("Core Path B Scenarios (S11–S20, 100% Closed)")
    ax1.set_title("Core Shortage Fulfillment (S11–S20, n = 10)")
    ax1.grid(axis="y", linestyle="--", alpha=0.5)
    ax1.legend(loc="upper left", fontsize=8.5)

    q21 = s21["quantities"]
    ax2.bar([0], [q21["receivedQty"]], width=0.45, color="#3b9ae1")
    ax2.bar([0], [q21["confirmedReplacementQty"]], bottom=[q21["receivedQty"]], width=0.45, color="#66bb6a")
    ax2.bar(
        [0],
        [q21["remainingShortageQty"]],
        bottom=[q21["receivedQty"] + q21["confirmedReplacementQty"]],
        width=0.45,
        color="#ef5350",
    )
    ax2.set_xticks([0])
    ax2.set_xticklabels(["S21\n(Separate)"])
    ax2.set_ylim(0, 118)
    ax2.set_ylabel("STEEL-BOLT-M8 (PCS)")
    ax2.set_title("Boundary S21 (n = 1)\nPartialShortage")
    ax2.grid(axis="y", linestyle="--", alpha=0.5)
    ax2.annotate(
        "Deficit = 2 PCS\n(PartialShortage)",
        xy=(0, 99),
        xytext=(0, 108),
        ha="center",
        fontsize=8.5,
        fontweight="bold",
        color="#b91c1c",
        arrowprops={"arrowstyle": "->", "color": "#b91c1c"},
    )
    fig.suptitle("v3.0.1 Fulfillment & Replacement Burden: Core S11–S20 vs Separate Boundary S21", fontweight="bold", y=0.99)
    plt.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(charts_dir / "shortage_and_replacement_burden.png", dpi=300)
    plt.close(fig)

    # Chart 4: transaction_breakdown.png (Core 80 txs + S21 6 txs separate)
    fig, ax = plt.subplots(figsize=(10.5, 5.4), dpi=300)
    cats = [
        ("Complete Delivery\nPath A (10 ca × 2)", 20, "#2e7d32"),
        ("Standard Shortage\nPath B (6 ca × 6)", 36, "#fb8c00"),
        ("Severe (Zero Receipt)\nPath B (2 ca × 6)", 12, "#d32f2f"),
        ("Marginal (Short 1)\nPath B (2 ca × 6)", 12, "#1e88e5"),
        ("Boundary S21\nSeparate (1 ca × 6)", 6, "#c2185b"),
    ]
    x_pos = [0, 1, 2, 3, 4.35]
    bars = ax.bar(x_pos, [c[1] for c in cats], width=0.58, color=[c[2] for c in cats], edgecolor="#1f2937")
    ax.axvline(3.68, color="#4b5563", linestyle="--", linewidth=1.4)
    ax.text(1.5, 41.5, "Core v3.0.1 (S01–S20): 80 txs total", ha="center", fontweight="bold", fontsize=9.5, color="#111827")
    ax.text(4.35, 41.5, "Separate\nBoundary", ha="center", fontweight="bold", fontsize=9, color="#9d174d")
    ax.set_xticks(x_pos)
    ax.set_xticklabels([c[0] for c in cats], fontsize=9)
    ax.set_ylim(0, 46)
    ax.set_ylabel("On-Chain Transactions (Calls)")
    ax.set_title("v3.0.1-level2 On-Chain Transaction Breakdown (80 Core + 6 S21)")
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    for bar, (_, cnt, _) in zip(bars, cats):
        ax.text(bar.get_x() + bar.get_width() / 2, cnt + 0.8, f"{cnt} txs", ha="center", fontweight="bold")
    fig.text(
        0.5,
        0.01,
        "Note: v3.0.1 adds signed dispatchReplacementWithSig (6 txs/Path B -> 80 Core txs). Legacy v2.2 5-step simulation had 70 Core calls.",
        ha="center",
        fontsize=8.3,
        style="italic",
        color="#374151",
    )
    plt.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(charts_dir / "transaction_breakdown.png", dpi=300)
    plt.close(fig)

    # Chart 5: gas_cost_by_path.png (Directly from shared/ape_gas_results.json)
    core_gas = gas_data["coreSummary"]
    avg_fn = gas_data["averageGasPerFunction"]
    s21_gas = gas_data["boundaryS21"]
    s21_map = {step["functionName"]: step["gasUsed"] for step in s21_gas["perStepGas"]}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.6), dpi=300, gridspec_kw={"width_ratios": [1.0, 1.85]})

    wf_labels = ["Path A Avg\n(2 txs, Closed)", "Path B Avg\n(6 txs, Closed)", "Boundary S21\n(6 txs, Partial)"]
    wf_vals = [core_gas["pathAAvgWorkflowGas"], core_gas["pathBAvgWorkflowGas"], s21_gas["totalWorkflowGas"]]
    wf_colors = ["#2e7d32", "#fb8c00", "#c2185b"]
    b1 = ax1.bar(range(3), wf_vals, width=0.52, color=wf_colors, edgecolor="#1f2937")
    ax1.set_xticks(range(3))
    ax1.set_xticklabels(wf_labels, fontsize=9)
    ax1.set_ylim(0, max(wf_vals) * 1.18)
    ax1.set_ylabel("Total Workflow Gas (gasUsed)")
    ax1.set_title("Total Workflow Gas by Path (Ape)")
    ax1.grid(axis="y", linestyle="--", alpha=0.5)
    for bar, val in zip(b1, wf_vals):
        ax1.text(bar.get_x() + bar.get_width() / 2, val + 15000, f"{val:,}", ha="center", fontweight="bold", fontsize=9)

    fn_names = [
        "createDeliveryWithSig",
        "confirmReceiptWithSig",
        "proposeReplacement",
        "acceptReplacement",
        "dispatchReplacementWithSig",
        "confirmReplacementReceiptWithSig",
    ]
    short_fn = ["create\n(Step 1)", "confirmR1\n(Step 2)", "propose\n(Step 3)", "accept\n(Step 4)", "dispatch\n(Step 5)", "confirmR2\n(Step 6)"]
    pa_fn = [avg_fn["Path A"].get(fn, 0) for fn in fn_names]
    pb_fn = [avg_fn["Path B"].get(fn, 0) for fn in fn_names]
    s21_fn = [s21_map.get(fn, 0) for fn in fn_names]

    x = list(range(len(fn_names)))
    w = 0.26
    ax2.bar([i - w for i in x], pa_fn, width=w, color="#2e7d32", label="Path A Avg")
    ax2.bar(x, pb_fn, width=w, color="#fb8c00", label="Path B Avg")
    ax2.bar([i + w for i in x], s21_fn, width=w, color="#c2185b", label="Boundary S21")
    ax2.set_xticks(x)
    ax2.set_xticklabels(short_fn, fontsize=8.5)
    ax2.set_ylim(0, max(s21_fn) * 1.18)
    ax2.set_ylabel("Gas Used per Function")
    ax2.set_title("Per-Function Gas Breakdown (eth-tester, Vyper 0.4.3)")
    ax2.grid(axis="y", linestyle="--", alpha=0.5)
    ax2.legend(loc="upper right", fontsize=8.5)

    fig.suptitle("Ape Gas Benchmark (v3.0.1-level2) — Deployment Gas Separated: 2,903,356 gas", fontweight="bold", y=0.99)
    plt.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(charts_dir / "gas_cost_by_path.png", dpi=300)
    plt.close(fig)


def main() -> None:
    data_dir = Path(__file__).resolve().parents[1]
    repo_root = data_dir.parent
    parser = argparse.ArgumentParser(description="Export Core v3.0.1 CSVs, analytics JSON, and 300-DPI charts.")
    parser.add_argument("--fixture-dir", type=Path, default=data_dir / "snapshots" / "v3.0.1-level2")
    parser.add_argument("--shared-dir", type=Path, default=repo_root / "shared")
    parser.add_argument("--reports-dir", type=Path, default=repo_root / "blockchain" / "reports")
    parser.add_argument("--output-dir", type=Path, default=data_dir / "outputs")
    parser.add_argument("--skip-charts", action="store_true")
    args = parser.parse_args()

    summary = compute_and_export(
        fixture_dir=args.fixture_dir,
        shared_dir=args.shared_dir,
        reports_dir=args.reports_dir,
        output_dir=args.output_dir,
        skip_charts=args.skip_charts,
    )
    print(
        f"Analytics exported to {args.output_dir}: "
        f"{summary['coreSummary']['totalScenarios']} Core scenarios ({summary['coreSummary']['totalTransactions']} txs), "
        f"S21 separate ({summary['boundaryS21Separate']['txCount']} txs), "
        f"Path A avg gas={summary['apeGasResults']['coreSummary']['pathAAvgWorkflowGas']}, "
        f"Path B avg gas={summary['apeGasResults']['coreSummary']['pathBAvgWorkflowGas']}."
    )


if __name__ == "__main__":
    main()
