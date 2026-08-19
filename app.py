import os
import uuid
from pathlib import Path

import plotly.express as px
import streamlit as st

from src.analytics import (
    create_category_chart,
    create_color_chart,
    create_occasion_chart,
    create_season_chart,
    create_usage_chart,
    get_sustainability_insights,
    get_wardrobe_balance_insight,
    items_to_dataframe,
)
from src.database import (
    add_wardrobe_item,
    delete_wardrobe_item,
    get_all_wardrobe_items,
    increment_usage,
    init_db,
)
from src.recommendation_engine import generate_recommendation


BASE_DIR = Path(__file__).resolve().parent
IMAGE_DIR = BASE_DIR / "data" / "images"

CATEGORIES = [
    "Top",
    "T-Shirt",
    "Shirt",
    "Kurta",
    "Bottom",
    "Jeans",
    "Trousers",
    "Skirt",
    "Shorts",
    "Dress",
    "Jacket",
    "Blazer",
    "Shoes",
    "Accessory",
]

COLORS = [
    "Black",
    "White",
    "Grey",
    "Beige",
    "Brown",
    "Blue",
    "Navy",
    "Red",
    "Pink",
    "Purple",
    "Green",
    "Olive",
    "Yellow",
    "Orange",
    "Maroon",
    "Other",
]

STYLES = [
    "Casual",
    "Formal",
    "Smart Casual",
    "Streetwear",
    "Traditional",
    "Minimal",
    "Sporty",
    "Party",
]

SEASONS = [
    "All Season",
    "Summer",
    "Winter",
    "Monsoon",
    "Spring",
    "Autumn",
]

OCCASIONS = [
    "Casual",
    "College",
    "Office",
    "Interview",
    "Party",
    "Date",
    "Wedding",
    "Travel",
    "Sports",
]

FORMALITY_LEVELS = [
    "Casual",
    "Semi-Formal",
    "Formal",
]

NAVIGATION = [
    ("🏠", "Home"),
    ("＋", "Add Item"),
    ("♙", "Wardrobe"),
    ("✦", "Recommendations"),
    ("💡", "Outfit Ideas"),
    ("▥", "Analytics"),
    ("▣", "Lookbook"),
    ("▣", "Calendar"),
    ("♡", "Favorites"),
    ("⚙", "Settings"),
]


def setup_project() -> None:
    """Create required folders and initialize the SQLite database."""
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    init_db()


def load_css() -> None:
    """Load custom root style.css."""
    with open("style.css", encoding="utf-8") as file:
        st.markdown(
            f"<style>{file.read()}</style>",
            unsafe_allow_html=True,
        )


def save_uploaded_image(uploaded_file) -> str | None:
    """Save uploaded image to data/images and return its local path."""
    if uploaded_file is None:
        return None

    file_extension = Path(uploaded_file.name).suffix.lower()
    unique_filename = f"{uuid.uuid4().hex}{file_extension}"
    image_path = IMAGE_DIR / unique_filename

    with open(image_path, "wb") as image_file:
        image_file.write(uploaded_file.getbuffer())

    return str(image_path)


def remove_image(image_path: str | None) -> None:
    """Remove the stored image file for a deleted wardrobe item."""
    if not image_path:
        return

    try:
        path = Path(image_path)
        if path.exists() and path.is_file():
            path.unlink()
    except OSError:
        pass


def item_image_exists(item: dict) -> bool:
    """Return True if an item has a readable local image."""
    image_path = item.get("image_path")
    return bool(image_path and os.path.exists(image_path))


def get_image_items(items: list[dict], limit: int = 4) -> list[dict]:
    """Return wardrobe items with images, followed by any remaining items."""
    image_items = [item for item in items if item_image_exists(item)]
    remaining_items = [item for item in items if not item_image_exists(item)]
    return (image_items + remaining_items)[:limit]


def show_sidebar() -> None:
    """Render dashboard navigation in the fixed left sidebar."""
    with st.sidebar:
        st.markdown("<p class='sidebar-logo'>VELOURA</p>", unsafe_allow_html=True)
        st.markdown(
            "<p class='sidebar-subtitle'>Smart Digital Wardrobe</p>",
            unsafe_allow_html=True,
        )

        st.markdown("<p class='sidebar-label'>Menu</p>", unsafe_allow_html=True)

        for icon, page_name in NAVIGATION:
            button_type = (
                "primary"
                if st.session_state["page"] == page_name
                else "secondary"
            )

            if st.button(
                f"{icon}  {page_name}",
                key=f"nav_{page_name}",
                type=button_type,
                use_container_width=True,
            ):
                st.session_state["page"] = page_name
                st.rerun()

        st.markdown(
            """
            <div class="sidebar-quote">
                <p>“Style is a way to say who you are without having to speak.”</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div class="sidebar-profile">
                <div class="profile-avatar">S</div>
                <div>
                    <p class="profile-name">Saanvie</p>
                    <p class="profile-role">Style Curator</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def show_top_header() -> None:
    """Render the dashboard search and profile header."""
    st.markdown(
        """
        <div class="dashboard-header">
            <div class="dashboard-search">
                <span>⌕</span>
                <p>Search items, outfits, vibes...</p>
            </div>
            <div class="header-profile">
                <div class="header-bell">♧</div>
                <div class="header-avatar">S</div>
                <div>
                    <p class="header-user">Saanvie &nbsp;⌄</p>
                    <p class="header-handle">Personal wardrobe</p>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def show_page_heading(eyebrow: str, title: str, description: str) -> None:
    """Show a premium section title."""
    st.markdown(
        f"""
        <p class="eyebrow">{eyebrow}</p>
        <h2 class="section-heading" style="margin-top:0;">{title}</h2>
        <p style="max-width:650px; color:#dac9b7; font-size:0.84rem; line-height:1.65;">
            {description}
        </p>
        """,
        unsafe_allow_html=True,
    )


def show_item_actions(item: dict) -> None:
    """Keep mark-as-worn and delete functionality accessible."""
    with st.expander("Manage piece"):
        st.caption(
            f"Season: {item['season']} · Occasion: {item['occasion']} · "
            f"Formality: {item['formality_level']}"
        )

        action_1, action_2 = st.columns(2)

        with action_1:
            if st.button(
                "Mark as worn",
                key=f"worn_{item['id']}",
                use_container_width=True,
            ):
                increment_usage(item["id"])
                st.success(f"{item['name']} marked as worn.")
                st.rerun()

        with action_2:
            if st.button(
                "Delete",
                key=f"delete_{item['id']}",
                use_container_width=True,
            ):
                remove_image(item.get("image_path"))
                delete_wardrobe_item(item["id"])
                st.success(f"{item['name']} removed from your wardrobe.")
                st.rerun()


def show_wardrobe_card(item: dict) -> None:
    """Render one wardrobe item as a visual fashion card."""
    st.markdown("<div class='wardrobe-card-marker'></div>", unsafe_allow_html=True)

    with st.container(border=True):
        if item_image_exists(item):
            st.image(item["image_path"], use_container_width=True)
        else:
            st.markdown(
                "<div class='card-image-placeholder'>✦</div>",
                unsafe_allow_html=True,
            )

        st.markdown(
            f"<p class='item-name'>{item['name']}</p>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<p class='item-meta'>{item['category']} · {item['color']}</p>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""
            <p class="item-detail">
                <b>{item['season']}</b> season · {item['occasion']}<br>
                Worn <b>{item['times_used']}</b> time(s) &nbsp; ♡
            </p>
            """,
            unsafe_allow_html=True,
        )

        show_item_actions(item)


def show_outfit_collage(items: list[dict]) -> None:
    """Display database wardrobe images in an outfit collage."""
    collage_items = get_image_items(items, limit=4)

    st.markdown("<div class='outfit-collage'>", unsafe_allow_html=True)

    for item in collage_items:
        if item_image_exists(item):
            st.markdown(
                f"<img src='data:image/png;base64,' style='display:none;'>",
                unsafe_allow_html=True,
            )
            st.image(item["image_path"], use_container_width=True)
        else:
            st.markdown(
                "<div class='outfit-placeholder'>✦</div>",
                unsafe_allow_html=True,
            )

    while len(collage_items) < 4:
        st.markdown(
            "<div class='outfit-placeholder'>✦</div>",
            unsafe_allow_html=True,
        )
        collage_items.append({})

    st.markdown("</div>", unsafe_allow_html=True)


def create_dark_color_chart(dataframe):
    """Create a wardrobe color chart suited to the dark UI."""
    if dataframe.empty:
        return None

    color_counts = (
        dataframe["color"]
        .value_counts()
        .head(8)
        .reset_index()
    )
    color_counts.columns = ["Color", "Count"]

    figure = px.pie(
        color_counts,
        names="Color",
        values="Count",
        hole=0.62,
        color_discrete_sequence=[
            "#dac9b7",
            "#a77e7d",
            "#78665b",
            "#b39b86",
            "#713e42",
            "#c8c8c2",
            "#5e6e72",
            "#9e8978",
        ],
    )

    figure.update_traces(
        textinfo="percent",
        textfont_color="#f3ece3",
        marker=dict(line=dict(color="#241d1a", width=2)),
    )

    figure.update_layout(
        title="Most Worn Colors",
        title_font=dict(
            family="Playfair Display, Georgia, serif",
            size=21,
            color="#f3ece3",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans, Arial, sans-serif", color="#dac9b7"),
        legend=dict(
            font=dict(color="#dac9b7"),
            bgcolor="rgba(0,0,0,0)",
        ),
        margin=dict(l=10, r=10, t=52, b=10),
        height=340,
    )

    return figure


def create_usage_over_time_chart(dataframe):
    """Create a usage chart from current stored wardrobe data."""
    if dataframe.empty:
        return None

    usage_data = dataframe.copy()

    if "created_at" not in usage_data.columns:
        return None

    usage_data["created_at"] = st.session_state.get(
        "safe_created_at",
        usage_data["created_at"],
    )

    usage_data["created_at"] = usage_data["created_at"].fillna(
        usage_data["created_at"].min()
    )

    usage_data["created_at"] = usage_data["created_at"].dt.date

    grouped_data = (
        usage_data.groupby("created_at", as_index=False)["times_used"]
        .sum()
    )

    if grouped_data.empty:
        return None

    figure = px.line(
        grouped_data,
        x="created_at",
        y="times_used",
        markers=True,
    )

    figure.update_traces(
        line=dict(color="#dac9b7", width=3),
        marker=dict(
            color="#713e42",
            size=8,
            line=dict(color="#f3ece3", width=1),
        ),
        fill="tozeroy",
        fillcolor="rgba(167, 126, 125, 0.18)",
    )

    figure.update_layout(
        title="Usage Over Time",
        title_font=dict(
            family="Playfair Display, Georgia, serif",
            size=21,
            color="#f3ece3",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans, Arial, sans-serif", color="#dac9b7"),
        xaxis=dict(
            title="Archive timeline",
            gridcolor="rgba(243,236,227,0.10)",
            linecolor="rgba(243,236,227,0.18)",
        ),
        yaxis=dict(
            title="Total wears",
            gridcolor="rgba(243,236,227,0.10)",
            linecolor="rgba(243,236,227,0.18)",
        ),
        margin=dict(l=10, r=10, t=52, b=10),
        height=340,
    )

    return figure


def show_home_page() -> None:
    """Render the main premium fashion operating system dashboard."""
    items = get_all_wardrobe_items()
    dataframe = items_to_dataframe(items)
    insights = get_sustainability_insights(dataframe)

    hero_column, outfit_column = st.columns([2.05, 1], gap="large")

    with hero_column:
        st.markdown(
            """
            <section class="hero-card">
                <div class="hero-content">
                    <p class="eyebrow">Your personal fashion space</p>
                    <p class="hero-welcome">Welcome back,</p>
                    <h1 class="hero-name">Saanvie</h1>
                    <p class="hero-statement">Your wardrobe,<br>curated to perfection.</p>
                    <p class="hero-description">
                        Explore your archive, rediscover your favourites, and
                        let Veloura build looks around the life you are living.
                    </p>
                </div>
            </section>
            """,
            unsafe_allow_html=True,
        )

        if st.button(
            "Explore wardrobe →",
            key="hero_wardrobe_button",
        ):
            st.session_state["page"] = "Wardrobe"
            st.rerun()

    with outfit_column:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown(
            "<p class='outfit-title'>AI Outfit Pick For You ✦</p>",
            unsafe_allow_html=True,
        )

        if items:
            recommended_items = get_image_items(items, limit=4)

            image_grid_columns = st.columns(2, gap="small")
            for index, item in enumerate(recommended_items):
                with image_grid_columns[index % 2]:
                    if item_image_exists(item):
                        st.image(item["image_path"], use_container_width=True)
                    else:
                        st.markdown(
                            "<div class='outfit-placeholder'>✦</div>",
                            unsafe_allow_html=True,
                        )
        else:
            placeholder_columns = st.columns(2, gap="small")
            for index in range(4):
                with placeholder_columns[index % 2]:
                    st.markdown(
                        "<div class='outfit-placeholder'>✦</div>",
                        unsafe_allow_html=True,
                    )

        st.markdown(
            "<p class='outfit-link'>A look from your archive</p>",
            unsafe_allow_html=True,
        )

        if st.button(
            "View full outfit →",
            key="home_recommendation_button",
            use_container_width=True,
        ):
            st.session_state["page"] = "Recommendations"
            st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(
        "<h2 class='section-heading'>What's the vibe today?</h2>",
        unsafe_allow_html=True,
    )

    vibe_names = [
        "MINIMAL",
        "OLD MONEY",
        "DATE NIGHT",
        "STREETWEAR",
        "COZY DAY",
        "VACATION",
    ]

    vibe_backgrounds = [
        "linear-gradient(135deg, #a58d7e, #41342e)",
        "linear-gradient(135deg, #7b6954, #27221e)",
        "linear-gradient(135deg, #8c5d64, #2d2020)",
        "linear-gradient(135deg, #596069, #292927)",
        "linear-gradient(135deg, #a18068, #4a3428)",
        "linear-gradient(135deg, #667a7b, #293a39)",
    ]

    vibe_columns = st.columns(6, gap="small")

    for index, vibe_name in enumerate(vibe_names):
        with vibe_columns[index]:
            st.markdown(
                f"""
                <div class="vibe-card"
                    style="--vibe-bg: {vibe_backgrounds[index]};">
                    <p>{vibe_name}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown(
        "<h2 class='section-heading'>Wardrobe overview</h2>",
        unsafe_allow_html=True,
    )

    most_worn_name = "—"
    if insights["most_worn_item"]:
        most_worn_name = insights["most_worn_item"]["name"]

    sustainability_score = round(
        max(0, 100 - insights["underused_percentage"])
    )

    stat_1, stat_2, stat_3, stat_4 = st.columns(4, gap="small")
    stat_1.metric("Total Items", insights["total_items"])
    stat_2.metric("Outfits Created", len(items))
    stat_3.metric("Most Worn Item", most_worn_name)
    stat_4.metric("Sustainability Score", f"{sustainability_score}%")

    st.markdown(
        "<h2 class='section-heading'>Wardrobe analytics</h2>",
        unsafe_allow_html=True,
    )

    analytics_left, analytics_right = st.columns(2, gap="large")

    if dataframe.empty:
        st.info("Add pieces to your wardrobe to unlock visual insights.")
    else:
        with analytics_left:
            color_chart = create_dark_color_chart(dataframe)
            if color_chart:
                st.plotly_chart(color_chart, use_container_width=True)

        with analytics_right:
            usage_chart = create_usage_over_time_chart(dataframe)
            if usage_chart:
                st.plotly_chart(usage_chart, use_container_width=True)

    st.markdown(
        "<h2 class='section-heading'>Recent outfit recommendations</h2>",
        unsafe_allow_html=True,
    )

    recommendation_columns = st.columns(3, gap="medium")

    outfit_titles = [
        "The everyday edit",
        "A polished moment",
        "After-hours layers",
    ]

    image_items = get_image_items(items, limit=6)

    for column_index, column in enumerate(recommendation_columns):
        with column:
            st.markdown("<div class='glass-card'>", unsafe_allow_html=True)

            image_row = st.columns(2, gap="small")
            first_index = column_index * 2
            outfit_pair = image_items[first_index:first_index + 2]

            for image_index in range(2):
                with image_row[image_index]:
                    if image_index < len(outfit_pair) and item_image_exists(
                        outfit_pair[image_index]
                    ):
                        st.image(
                            outfit_pair[image_index]["image_path"],
                            use_container_width=True,
                        )
                    else:
                        st.markdown(
                            "<div class='outfit-placeholder'>✦</div>",
                            unsafe_allow_html=True,
                        )

            st.markdown(
                f"<p class='item-name'>{outfit_titles[column_index]}</p>",
                unsafe_allow_html=True,
            )
            st.markdown(
                "<p class='item-meta'>Curated from your archive</p>",
                unsafe_allow_html=True,
            )
            st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(
        """
        <section class="bottom-cta">
            <h2>Every outfit tells a story.</h2>
            <p>What’s yours today?</p>
        </section>
        """,
        unsafe_allow_html=True,
    )


def show_add_item_page() -> None:
    """Keep original add-item workflow inside the redesigned UI."""
    show_page_heading(
        "The Atelier",
        "Add a new piece.",
        "Build your visual archive with the pieces that shape your style.",
    )

    with st.form("add_item_form", clear_on_submit=True):
        left_column, right_column = st.columns(2, gap="large")

        with left_column:
            name = st.text_input(
                "Item name *",
                placeholder="Example: Navy blue formal shirt",
            )
            category = st.selectbox("Category *", CATEGORIES)
            color = st.selectbox("Color *", COLORS)
            style = st.selectbox("Style *", STYLES)

        with right_column:
            season = st.selectbox("Season *", SEASONS)
            occasion = st.selectbox("Occasion *", OCCASIONS)
            formality_level = st.selectbox(
                "Formality level *",
                FORMALITY_LEVELS,
            )
            uploaded_image = st.file_uploader(
                "Add visual reference (optional)",
                type=["jpg", "jpeg", "png", "webp"],
            )

        submitted = st.form_submit_button(
            "Add to wardrobe",
            use_container_width=True,
        )

        if submitted:
            if not name.strip():
                st.error("Please enter a name for the wardrobe item.")
                return

            image_path = save_uploaded_image(uploaded_image)

            add_wardrobe_item(
                name=name.strip(),
                category=category,
                color=color,
                style=style,
                season=season,
                occasion=occasion,
                formality_level=formality_level,
                image_path=image_path,
            )

            st.success(f"'{name.strip()}' was added to your wardrobe.")
            st.rerun()


def show_wardrobe_page() -> None:
    """Show wardrobe archive, filtering, and existing item controls."""
    items = get_all_wardrobe_items()

    show_page_heading(
        "Your Personal Archive",
        "My wardrobe.",
        f"{len(items)} piece(s) are currently part of your digital collection.",
    )

    if not items:
        st.info("Your wardrobe is empty. Add your first item from Add Item.")
        return

    filter_1, filter_2, filter_3 = st.columns([1.3, 1, 1], gap="medium")

    with filter_1:
        search_text = st.text_input(
            "Search wardrobe",
            placeholder="Search your archive...",
        )

    with filter_2:
        category_filter = st.selectbox(
            "Category",
            ["All", "Tops", "Bottoms", "Outerwear", "Footwear", "Accessories"],
        )

    with filter_3:
        season_filter = st.selectbox(
            "Season",
            ["All"] + sorted({item["season"] for item in items}),
        )

    category_mapping = {
        "Tops": {"Top", "T-Shirt", "Shirt", "Kurta"},
        "Bottoms": {"Bottom", "Jeans", "Trousers", "Skirt", "Shorts"},
        "Outerwear": {"Jacket", "Blazer"},
        "Footwear": {"Shoes"},
        "Accessories": {"Accessory"},
    }

    filtered_items = items

    if search_text.strip():
        filtered_items = [
            item
            for item in filtered_items
            if search_text.lower() in item["name"].lower()
        ]

    if category_filter != "All":
        filtered_items = [
            item
            for item in filtered_items
            if item["category"] in category_mapping[category_filter]
        ]

    if season_filter != "All":
        filtered_items = [
            item
            for item in filtered_items
            if item["season"] == season_filter
        ]

    st.caption(
        f"Showing {len(filtered_items)} of {len(items)} archived item(s)."
    )

    if not filtered_items:
        st.warning("No wardrobe items match these filters.")
        return

    for start_index in range(0, len(filtered_items), 4):
        row_items = filtered_items[start_index:start_index + 4]
        row_columns = st.columns(4, gap="medium")

        for column_index, item in enumerate(row_items):
            with row_columns[column_index]:
                show_wardrobe_card(item)


def show_recommendations_page() -> None:
    """Keep the existing outfit recommendation engine fully operational."""
    show_page_heading(
        "The Outfit Studio",
        "An outfit, thoughtfully selected.",
        "Choose your context and let Veloura curate a look from your archive.",
    )

    all_items = get_all_wardrobe_items()

    if not all_items:
        st.info("Add wardrobe items before generating recommendations.")
        return

    control_1, control_2, control_3 = st.columns(3, gap="medium")

    with control_1:
        selected_occasion = st.selectbox(
            "Occasion",
            ["Any"] + OCCASIONS,
            key="recommendation_occasion",
        )

    with control_2:
        selected_season = st.selectbox(
            "Season",
            ["Any"] + SEASONS,
            key="recommendation_season",
        )

    with control_3:
        selected_style = st.selectbox(
            "Style",
            ["Any"] + STYLES,
            key="recommendation_style",
        )

    if st.button(
        "Curate my outfit ✦",
        type="primary",
        use_container_width=True,
    ):
        recommendation = generate_recommendation(
            items=all_items,
            occasion=selected_occasion,
            season=selected_season,
            style=selected_style,
        )

        if not recommendation["outfit"]:
            st.warning(
                "No complete match was found. Try selecting 'Any' for one "
                "or more filters, or add more pieces to your wardrobe."
            )
            return

        st.session_state["recommendation"] = recommendation

    recommendation = st.session_state.get("recommendation")

    if not recommendation:
        st.markdown(
            """
            <div class="glass-card" style="margin-top:1.4rem;">
                <p class="outfit-title">Ready when you are</p>
                <p style="margin:0.7rem 0 0; color:#dac9b7;">
                    Your next outfit will be selected from the pieces already
                    living in your archive.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    outfit = recommendation["outfit"]
    score_details = recommendation["score_details"]

    score_column, note_column = st.columns([0.8, 2.2], gap="large")

    with score_column:
        st.metric(
            "Outfit Match",
            f"{score_details['score']} / 100",
        )

    with note_column:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown(
            "<p class='outfit-title'>AI Styling Note</p>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<p style='margin:0.65rem 0; color:#f3ece3;'>"
            f"{score_details['message']}</p>",
            unsafe_allow_html=True,
        )
        st.caption(
            f"Occasion {score_details['occasion_score']}/30 · "
            f"Season {score_details['season_score']}/25 · "
            f"Style {score_details['style_score']}/20 · "
            f"Colours {score_details['color_score']}/15 · "
            f"Completeness {score_details['completeness_score']}/10"
        )
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(
        "<h2 class='section-heading'>Your curated look</h2>",
        unsafe_allow_html=True,
    )

    outfit_columns = st.columns(min(len(outfit), 4), gap="medium")

    for index, item in enumerate(outfit):
        with outfit_columns[index % len(outfit_columns)]:
            show_wardrobe_card(item)


def show_analytics_page() -> None:
    """Use existing analytics.py functions in a redesigned presentation."""
    items = get_all_wardrobe_items()
    dataframe = items_to_dataframe(items)
    insights = get_sustainability_insights(dataframe)

    show_page_heading(
        "Wardrobe Intelligence",
        "Analytics, with feeling.",
        "A closer look at how your style evolves and how your pieces are lived in.",
    )

    metric_1, metric_2, metric_3, metric_4 = st.columns(4, gap="small")

    metric_1.metric("Total Items", insights["total_items"])
    metric_2.metric("Total Wears", insights["total_wears"])
    metric_3.metric("Average Wears", insights["average_wears"])
    metric_4.metric("Underused Items", insights["underused_count"])

    if dataframe.empty:
        st.info("Add wardrobe items to unlock analytics.")
        return

    first_chart, second_chart = st.columns(2, gap="large")

    with first_chart:
        st.plotly_chart(
            create_category_chart(dataframe),
            use_container_width=True,
        )

    with second_chart:
        st.plotly_chart(
            create_season_chart(dataframe),
            use_container_width=True,
        )

    third_chart, fourth_chart = st.columns(2, gap="large")

    with third_chart:
        st.plotly_chart(
            create_occasion_chart(dataframe),
            use_container_width=True,
        )

    with fourth_chart:
        st.plotly_chart(
            create_color_chart(dataframe),
            use_container_width=True,
        )

    st.plotly_chart(
        create_usage_chart(dataframe),
        use_container_width=True,
    )

    st.markdown(
        "<h2 class='section-heading'>Sustainability note</h2>",
        unsafe_allow_html=True,
    )

    left_insight, right_insight = st.columns([1.15, 0.85], gap="large")

    with left_insight:
        st.info(insights["sustainability_message"])
        st.write(get_wardrobe_balance_insight(dataframe))

        if insights["most_worn_item"]:
            most_worn = insights["most_worn_item"]
            st.success(
                f"Most worn item: **{most_worn['name']}** "
                f"({most_worn['times_used']} wear(s))."
            )

    with right_insight:
        st.metric(
            "Sustainability Score",
            f"{round(max(0, 100 - insights['underused_percentage']))}%",
        )

        underused_items = insights["underused_items"]

        if not underused_items.empty:
            st.caption("Items worn fewer than 3 times")
            st.dataframe(
                underused_items[
                    ["name", "category", "color", "times_used"]
                ].rename(
                    columns={
                        "name": "Item",
                        "category": "Category",
                        "color": "Color",
                        "times_used": "Times worn",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.success("Every piece is being worn with intention.")


def show_placeholder_page(page_name: str) -> None:
    """Show non-backend navigation pages without affecting working features."""
    page_content = {
        "Outfit Ideas": (
            "Outfit Ideas",
            "Save inspiration, then bring it to life from your own archive.",
        ),
        "Lookbook": (
            "The Lookbook",
            "Your future lookbook will collect favourite outfits and visual stories.",
        ),
        "Calendar": (
            "Wardrobe Calendar",
            "Plan outfits around events, routines, and the seasons ahead.",
        ),
        "Favorites": (
            "Favourite Pieces",
            "A dedicated space for the pieces you reach for again and again.",
        ),
        "Settings": (
            "Settings",
            "Personalise your Veloura experience while keeping your archive private.",
        ),
    }

    title, description = page_content[page_name]

    show_page_heading(
        "Coming Soon",
        title,
        description,
    )

    st.markdown(
        """
        <div class="glass-card">
            <p class="outfit-title">Veloura is evolving</p>
            <p style="margin:0.7rem 0 0; color:#dac9b7; line-height:1.7;">
                This interface section is ready for future expansion. Your
                wardrobe archive, outfit recommendations, and analytics remain
                fully available through the active dashboard sections.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    """Start the Veloura Streamlit dashboard."""
    st.set_page_config(
        page_title="VELOURA | Smart Digital Wardrobe",
        page_icon="✦",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    setup_project()

    if "page" not in st.session_state:
        st.session_state["page"] = "Home"

    load_css()
    show_sidebar()
    show_top_header()

    selected_page = st.session_state["page"]

    if selected_page == "Home":
        show_home_page()
    elif selected_page == "Add Item":
        show_add_item_page()
    elif selected_page == "Wardrobe":
        show_wardrobe_page()
    elif selected_page == "Recommendations":
        show_recommendations_page()
    elif selected_page == "Analytics":
        show_analytics_page()
    else:
        show_placeholder_page(selected_page)


if __name__ == "__main__":
    main()