"""Feature engineering and helper utilities."""

import pandas as pd

import helpers


def test_add_features_handles_zero_pages():
    row = {c: 0 for c in helpers.NUMBER_COLS + helpers.SKEWED_COLS}
    row["VisitorType"] = "New_Visitor"
    out = helpers.add_features(pd.DataFrame([row]))
    assert out.loc[0, "total_pages"] == 0
    assert out.loc[0, "avg_time_per_page"] == 0
    assert out.loc[0, "product_page_share"] == 0
    assert out.loc[0, "is_returning"] == 0


def test_add_features_values():
    row = {c: 0 for c in helpers.NUMBER_COLS + helpers.SKEWED_COLS}
    row.update(
        Administrative=1,
        ProductRelated=3,
        Administrative_Duration=10,
        ProductRelated_Duration=30,
        VisitorType="Returning_Visitor",
    )
    out = helpers.add_features(pd.DataFrame([row])).iloc[0]
    assert out.total_pages == 4 and out.total_duration == 40
    assert out.product_page_share == 0.75 and out.product_time_share == 0.75
    assert out.avg_time_per_page == 10 and out.is_returning == 1


def test_original_name_maps_one_hot_back():
    assert helpers.original_name("categories__Region_3") == "Region"
    assert helpers.original_name("numbers__ExitRates") == "ExitRates"


def test_threshold_table_net_value_formula():
    table = helpers.threshold_table([1, 0, 1, 0], [0.9, 0.8, 0.2, 0.1])
    row = table[table.threshold == 0.5].iloc[0]
    assert row.sessions_flagged == 2 and row.true_buyers_caught == 1
    assert row.net_value == 1 * 50 * 0.2 - 2 * 5
