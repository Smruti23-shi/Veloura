# src/analytics.py

from typing import Any, Dict, List

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def items_to_dataframe(items: List[Dict[str, Any]]) -> pd.DataFrame:
    """
    Convert wardrobe item records into a Pandas DataFrame.
    Returns an empty DataFrame with expected columns if no items exist.
    """
    columns = [
        "id",
        "name",
        "category",
        "color",
        "style",
        "season",
        "occasion",
        "formality_level",
        "image_path",
        "times_used",
        "last_used",
        "created_at",
    ]

    if not items:
        return pd.DataFrame(columns=columns)

    dataframe = pd.DataFrame(items)

    for column in columns:
        if column not in dataframe.columns:
            dataframe[column] = None

    dataframe["times_used"] = pd.to_numeric(
        dataframe["times_used"],
        errors="coerce",
    ).fillna(0)

    dataframe["last_used"] = pd.to_datetime(
        dataframe["last_used"],
        errors="coerce",
    )

    dataframe["created_at"] = pd.to_datetime(
        dataframe["created_at"],
        errors="coerce",
    )

    return dataframe[columns]


def create_category_chart(dataframe: pd.DataFrame) -> go.Figure:
    """Create a bar chart for wardrobe items by category."""
    if dataframe.empty:
        return create_empty_chart("Add wardrobe items to view category analytics.")

    category_counts = (
        dataframe["category"]
        .value_counts()
        .reset_index()
    )
    category_counts.columns = ["Category", "Count"]

    figure = px.bar(
        category_counts,
        x="Category",
        y="Count",
        color="Category",
        text="Count",
        title="Wardrobe Items by Category",
        color_discrete_sequence=px.colors.qualitative.Set2,
    )

    figure.update_layout(
        showlegend=False,
        xaxis_title="Category",
        yaxis_title="Number of Items",
        template="plotly_white",
    )

    figure.update_traces(textposition="outside")

    return figure


def create_season_chart(dataframe: pd.DataFrame) -> go.Figure:
    """Create a donut chart for wardrobe items by season."""
    if dataframe.empty:
        return create_empty_chart("Add wardrobe items to view season analytics.")

    season_counts = (
        dataframe["season"]
        .value_counts()
        .reset_index()
    )
    season_counts.columns = ["Season", "Count"]

    figure = px.pie(
        season_counts,
        names="Season",
        values="Count",
        hole=0.45,
        title="Wardrobe Distribution by Season",
        color_discrete_sequence=px.colors.qualitative.Pastel,
    )

    figure.update_traces(
        textposition="inside",
        textinfo="percent+label",
    )

    figure.update_layout(template="plotly_white")

    return figure


def create_occasion_chart(dataframe: pd.DataFrame) -> go.Figure:
    """Create a bar chart for wardrobe items by occasion."""
    if dataframe.empty:
        return create_empty_chart("Add wardrobe items to view occasion analytics.")

    occasion_counts = (
        dataframe["occasion"]
        .value_counts()
        .reset_index()
    )
    occasion_counts.columns = ["Occasion", "Count"]

    figure = px.bar(
        occasion_counts,
        x="Occasion",
        y="Count",
        color="Count",
        text="Count",
        title="Wardrobe Items by Occasion",
        color_continuous_scale="PuRd",
    )

    figure.update_layout(
        xaxis_title="Occasion",
        yaxis_title="Number of Items",
        template="plotly_white",
        coloraxis_showscale=False,
    )

    figure.update_traces(textposition="outside")

    return figure


def create_usage_chart(dataframe: pd.DataFrame) -> go.Figure:
    """Create a horizontal chart showing clothing item usage."""
    if dataframe.empty:
        return create_empty_chart("Add wardrobe items to view usage analytics.")

    usage_data = dataframe.copy()
    usage_data = usage_data.sort_values(
        by="times_used",
        ascending=True,
    )

    figure = px.bar(
        usage_data,
        x="times_used",
        y="name",
        orientation="h",
        color="category",
        title="How Often Each Item Has Been Worn",
        labels={
            "times_used": "Times Worn",
            "name": "Wardrobe Item",
            "category": "Category",
        },
        color_discrete_sequence=px.colors.qualitative.Set3,
    )

    figure.update_layout(
        template="plotly_white",
        yaxis_title="",
        xaxis_title="Times Worn",
    )

    return figure


def create_color_chart(dataframe: pd.DataFrame) -> go.Figure:
    """Create a chart showing the most common colors."""
    if dataframe.empty:
        return create_empty_chart("Add wardrobe items to view color analytics.")

    color_counts = (
        dataframe["color"]
        .value_counts()
        .head(10)
        .reset_index()
    )
    color_counts.columns = ["Color", "Count"]

    figure = px.bar(
        color_counts,
        x="Color",
        y="Count",
        text="Count",
        title="Most Common Wardrobe Colors",
        color="Color",
        color_discrete_sequence=px.colors.qualitative.Safe,
    )

    figure.update_layout(
        showlegend=False,
        template="plotly_white",
        xaxis_title="Color",
        yaxis_title="Number of Items",
    )

    figure.update_traces(textposition="outside")

    return figure


def create_empty_chart(message: str) -> go.Figure:
    """Return an empty Plotly chart with an informative message."""
    figure = go.Figure()

    figure.add_annotation(
        text=message,
        x=0.5,
        y=0.5,
        showarrow=False,
        font={"size": 16, "color": "#6B7280"},
    )

    figure.update_layout(
        template="plotly_white",
        xaxis={"visible": False},
        yaxis={"visible": False},
        height=350,
    )

    return figure


def get_sustainability_insights(
    dataframe: pd.DataFrame,
    underuse_threshold: int = 3,
) -> Dict[str, Any]:
    """
    Calculate wardrobe sustainability and usage insights.

    An item is treated as underused if it has been worn fewer times
    than the specified threshold.
    """
    if dataframe.empty:
        return {
            "total_items": 0,
            "total_wears": 0,
            "average_wears": 0.0,
            "underused_count": 0,
            "underused_percentage": 0.0,
            "underused_items": pd.DataFrame(),
            "most_worn_item": None,
            "sustainability_message": (
                "Add wardrobe items to receive sustainability insights."
            ),
        }

    total_items = len(dataframe)
    total_wears = int(dataframe["times_used"].sum())
    average_wears = round(total_wears / total_items, 2)

    underused_items = dataframe[
        dataframe["times_used"] < underuse_threshold
    ].copy()

    underused_count = len(underused_items)
    underused_percentage = round(
        (underused_count / total_items) * 100,
        1,
    )

    most_worn_row = dataframe.loc[dataframe["times_used"].idxmax()]
    most_worn_item = {
        "name": most_worn_row["name"],
        "times_used": int(most_worn_row["times_used"]),
    }

    if underused_percentage == 0:
        sustainability_message = (
            "Excellent! Every wardrobe item is being used regularly."
        )
    elif underused_percentage <= 30:
        sustainability_message = (
            "Your wardrobe usage is healthy. Try styling the few underused "
            "items in new combinations."
        )
    elif underused_percentage <= 60:
        sustainability_message = (
            "Several clothes are underused. Create new outfits around them "
            "before purchasing similar items."
        )
    else:
        sustainability_message = (
            "A large part of your wardrobe is underused. Focus on repeating, "
            "restyling, donating, or swapping clothes you rarely wear."
        )

    return {
        "total_items": total_items,
        "total_wears": total_wears,
        "average_wears": average_wears,
        "underused_count": underused_count,
        "underused_percentage": underused_percentage,
        "underused_items": underused_items,
        "most_worn_item": most_worn_item,
        "sustainability_message": sustainability_message,
    }


def get_wardrobe_balance_insight(dataframe: pd.DataFrame) -> str:
    """Return a simple insight about the most common wardrobe category."""
    if dataframe.empty:
        return "Add items to discover whether your wardrobe is balanced."

    category_counts = dataframe["category"].value_counts()

    most_common_category = category_counts.index[0]
    most_common_count = int(category_counts.iloc[0])
    total_items = len(dataframe)

    percentage = round((most_common_count / total_items) * 100, 1)

    return (
        f"{most_common_category} is your largest category with "
        f"{most_common_count} item(s), representing {percentage}% "
        f"of your wardrobe."
    )