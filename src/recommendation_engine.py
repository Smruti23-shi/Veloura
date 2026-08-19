# src/recommendation_engine.py

from itertools import product
from typing import Any, Dict, List, Optional


def normalize(value: Any) -> str:
    """Convert a value to lowercase text for safe comparisons."""
    if value is None:
        return ""

    return str(value).strip().lower()


def matches_filter(item: Dict[str, Any], field: str, selected_value: Optional[str]) -> bool:
    """
    Return True when an item matches the selected filter.

    The value 'Any' or an empty value means that the filter is ignored.
    """
    if not selected_value or normalize(selected_value) == "any":
        return True

    item_value = normalize(item.get(field))
    selected_value = normalize(selected_value)

    # Supports values such as 'Casual, Party'
    item_values = {
        value.strip()
        for value in item_value.split(",")
        if value.strip()
    }

    return selected_value in item_values or item_value == selected_value


def filter_items(
    items: List[Dict[str, Any]],
    occasion: Optional[str] = None,
    season: Optional[str] = None,
    style: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Filter wardrobe items using occasion, season, and style."""
    filtered_items = []

    for item in items:
        if not matches_filter(item, "occasion", occasion):
            continue

        if not matches_filter(item, "season", season):
            continue

        if not matches_filter(item, "style", style):
            continue

        filtered_items.append(item)

    return filtered_items


def get_color_family(color: Any) -> str:
    """Group common clothing colors into simple color families."""
    color = normalize(color)

    color_groups = {
        "neutral": {
            "black",
            "white",
            "grey",
            "gray",
            "beige",
            "cream",
            "brown",
            "navy",
            "khaki",
        },
        "blue": {"blue", "light blue", "sky blue", "denim"},
        "red": {"red", "maroon", "burgundy", "wine"},
        "green": {"green", "olive", "mint", "teal"},
        "yellow": {"yellow", "mustard", "gold"},
        "pink": {"pink", "peach", "coral"},
        "purple": {"purple", "lavender", "violet"},
        "orange": {"orange", "rust"},
    }

    for family, colors in color_groups.items():
        if color in colors:
            return family

    for family, colors in color_groups.items():
        if any(existing_color in color for existing_color in colors):
            return family

    return "other"


def colors_are_compatible(first_color: Any, second_color: Any) -> bool:
    """Check whether two clothing colors can be used together."""
    first_family = get_color_family(first_color)
    second_family = get_color_family(second_color)

    if first_family == "neutral" or second_family == "neutral":
        return True

    if first_family == second_family:
        return True

    compatible_pairs = {
        frozenset({"blue", "red"}),
        frozenset({"blue", "yellow"}),
        frozenset({"blue", "orange"}),
        frozenset({"green", "yellow"}),
        frozenset({"green", "pink"}),
        frozenset({"purple", "yellow"}),
        frozenset({"purple", "orange"}),
    }

    return frozenset({first_family, second_family}) in compatible_pairs


def get_category_priority(category: Any) -> int:
    """
    Return the preferred order for outfit items.

    Lower values are selected first.
    """
    category = normalize(category)

    category_order = {
        "top": 1,
        "shirt": 1,
        "t-shirt": 1,
        "kurta": 1,
        "bottom": 2,
        "trouser": 2,
        "trousers": 2,
        "jeans": 2,
        "pants": 2,
        "skirt": 2,
        "shorts": 2,
        "dress": 3,
        "outerwear": 4,
        "jacket": 4,
        "blazer": 4,
        "shoes": 5,
        "footwear": 5,
        "accessory": 6,
        "accessories": 6,
    }

    return category_order.get(category, 99)


def select_outfit_items(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Select a practical outfit from a list of wardrobe items.

    The function tries to include one item from different categories:
    top, bottom, outerwear, shoes, and accessory.
    """
    if not items:
        return []

    selected_items: List[Dict[str, Any]] = []
    used_categories = set()

    sorted_items = sorted(
        items,
        key=lambda item: (
            get_category_priority(item.get("category")),
            int(item.get("times_used") or 0),
        ),
    )

    for item in sorted_items:
        category = normalize(item.get("category"))

        if category in used_categories:
            continue

        if selected_items:
            compatible = all(
                colors_are_compatible(
                    selected_item.get("color"),
                    item.get("color"),
                )
                for selected_item in selected_items
            )

            if not compatible:
                continue

        selected_items.append(item)
        used_categories.add(category)

        if len(selected_items) >= 5:
            break

    return selected_items


def calculate_match_score(
    outfit: List[Dict[str, Any]],
    occasion: Optional[str] = None,
    season: Optional[str] = None,
    style: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Calculate an outfit match score from 0 to 100.

    Score components:
    - Occasion compatibility: 30 points
    - Season compatibility: 25 points
    - Style compatibility: 20 points
    - Color compatibility: 15 points
    - Outfit completeness: 10 points
    """
    if not outfit:
        return {
            "score": 0,
            "occasion_score": 0,
            "season_score": 0,
            "style_score": 0,
            "color_score": 0,
            "completeness_score": 0,
            "message": "No suitable wardrobe items were found.",
        }

    item_count = len(outfit)

    occasion_matches = sum(
        matches_filter(item, "occasion", occasion)
        for item in outfit
    )
    season_matches = sum(
        matches_filter(item, "season", season)
        for item in outfit
    )
    style_matches = sum(
        matches_filter(item, "style", style)
        for item in outfit
    )

    occasion_score = round((occasion_matches / item_count) * 30)
    season_score = round((season_matches / item_count) * 25)
    style_score = round((style_matches / item_count) * 20)

    color_pairs = list(product(outfit, outfit))
    color_pairs = [
        pair for pair in color_pairs
        if pair[0] is not pair[1]
    ]

    if color_pairs:
        compatible_pairs = sum(
            colors_are_compatible(
                first.get("color"),
                second.get("color"),
            )
            for first, second in color_pairs
        )
        color_score = round((compatible_pairs / len(color_pairs)) * 15)
    else:
        color_score = 15

    categories = {
        normalize(item.get("category"))
        for item in outfit
    }

    has_top = bool(
        categories.intersection({"top", "shirt", "t-shirt", "kurta", "dress"})
    )
    has_bottom = bool(
        categories.intersection(
            {
                "bottom",
                "trouser",
                "trousers",
                "jeans",
                "pants",
                "skirt",
                "shorts",
                "dress",
            }
        )
    )
    has_shoes = bool(
        categories.intersection({"shoes", "footwear"})
    )

    completeness_parts = sum([has_top, has_bottom, has_shoes])
    completeness_score = round((completeness_parts / 3) * 10)

    total_score = min(
        100,
        occasion_score
        + season_score
        + style_score
        + color_score
        + completeness_score,
    )

    return {
        "score": total_score,
        "occasion_score": occasion_score,
        "season_score": season_score,
        "style_score": style_score,
        "color_score": color_score,
        "completeness_score": completeness_score,
        "message": get_score_message(total_score),
    }


def get_score_message(score: int) -> str:
    """Return a user-friendly message for the match score."""
    if score >= 85:
        return "Excellent match! This outfit is highly compatible."
    if score >= 70:
        return "Great match! This outfit works well together."
    if score >= 50:
        return "Good match, but a few improvements are possible."
    return "Basic match. Try changing the colors, style, or clothing items."


def generate_recommendation(
    items: List[Dict[str, Any]],
    occasion: Optional[str] = None,
    season: Optional[str] = None,
    style: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Generate one outfit recommendation.

    Returns the selected outfit, score details, and filter information.
    """
    filtered_items = filter_items(
        items=items,
        occasion=occasion,
        season=season,
        style=style,
    )

    outfit = select_outfit_items(filtered_items)

    score_details = calculate_match_score(
        outfit=outfit,
        occasion=occasion,
        season=season,
        style=style,
    )

    return {
        "outfit": outfit,
        "score_details": score_details,
        "available_items": filtered_items,
        "filters": {
            "occasion": occasion,
            "season": season,
            "style": style,
        },
    }
    