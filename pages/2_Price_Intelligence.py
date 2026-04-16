import altair as alt
import streamlit as st

from app.core.config import APP_TITLE
from app.services.price_intelligence import (
    build_city_metrics,
    build_city_trend,
    build_event_feed,
    build_locality_breakdown,
    load_price_history,
    build_top_movers,
)


st.set_page_config(page_title=f"{APP_TITLE} | Price Intelligence", page_icon="📈", layout="wide")

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=Cormorant+Garamond:wght@600;700&display=swap');

    .stApp {
        background:
            radial-gradient(circle at top left, rgba(255, 191, 102, 0.18), transparent 25%),
            radial-gradient(circle at top right, rgba(33, 150, 243, 0.16), transparent 22%),
            linear-gradient(180deg, #f9f4eb 0%, #f3ede3 45%, #ffffff 100%);
    }

    html, body, [class*="css"] {
        font-family: 'Manrope', sans-serif;
        color: #16202d;
    }

    [data-testid="stMetricLabel"] {
        color: #6a7688 !important;
        font-weight: 600;
    }

    [data-testid="stMetricValue"] {
        color: #16202d !important;
    }

    [data-testid="stMetricDelta"] {
        color: #16202d !important;
    }

    .intel-hero {
        padding: 1.7rem 1.9rem;
        border-radius: 30px;
        background: linear-gradient(135deg, rgba(13, 20, 31, 0.95), rgba(31, 44, 67, 0.88));
        color: #f8f4ed;
        box-shadow: 0 32px 80px rgba(23, 27, 42, 0.18);
        margin-bottom: 1rem;
        border: 1px solid rgba(255,255,255,0.08);
    }

    .intel-kicker {
        text-transform: uppercase;
        letter-spacing: 0.18em;
        font-size: 0.75rem;
        color: rgba(248, 244, 237, 0.72);
    }

    .intel-title {
        margin: 0.35rem 0 0;
        font-size: 3.1rem;
        line-height: 0.92;
        font-family: 'Cormorant Garamond', serif;
    }

    .intel-copy {
        max-width: 760px;
        margin-top: 0.8rem;
        color: rgba(248, 244, 237, 0.84);
        line-height: 1.6;
        font-size: 0.98rem;
    }

    .hero-strip {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 0.9rem;
        margin-top: 1.25rem;
    }

    .hero-card {
        border-radius: 22px;
        padding: 1rem;
        background: rgba(255,255,255,0.08);
        border: 1px solid rgba(255,255,255,0.08);
    }

    .hero-label {
        font-size: 0.72rem;
        text-transform: uppercase;
        letter-spacing: 0.14em;
        color: rgba(248, 244, 237, 0.68);
    }

    .hero-value {
        font-size: 1.45rem;
        font-weight: 800;
        margin-top: 0.22rem;
    }

    .panel {
        background: rgba(255,255,255,0.93);
        border-radius: 24px;
        padding: 1rem;
        border: 1px solid rgba(16, 24, 40, 0.08);
        box-shadow: 0 18px 42px rgba(31, 39, 56, 0.08);
        margin-bottom: 1rem;
    }

    .chart-title {
        font-size: 0.95rem;
        font-weight: 700;
        color: #1f2a37;
        margin-bottom: 0.35rem;
    }

    .section-kicker {
        text-transform: uppercase;
        letter-spacing: 0.16em;
        font-size: 0.72rem;
        color: #657284;
        margin-bottom: 0.35rem;
    }

    .city-card {
        border-radius: 22px;
        padding: 1rem;
        color: #fff9f1;
        background: linear-gradient(145deg, #223654, #121d2c);
        box-shadow: 0 18px 42px rgba(25, 31, 44, 0.14);
        min-height: 230px;
        margin-bottom: 0.9rem;
    }

    .city-card h4 {
        margin: 0;
        font-size: 1.28rem;
        color: #fff9f1;
    }

    .city-copy {
        margin-top: 0.35rem;
        color: rgba(255, 249, 241, 0.78);
        font-size: 0.92rem;
    }

    .city-pill-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
        margin-top: 0.9rem;
    }

    .city-pill {
        border-radius: 999px;
        padding: 0.36rem 0.62rem;
        background: rgba(255,255,255,0.12);
        border: 1px solid rgba(255,255,255,0.16);
        font-size: 0.77rem;
    }

    .flow-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 0.85rem;
        margin-top: 0.75rem;
    }

    .flow-step {
        border-radius: 20px;
        padding: 0.95rem;
        background: linear-gradient(180deg, rgba(246,248,252,0.95), rgba(255,255,255,0.98));
        border: 1px solid rgba(22, 32, 45, 0.08);
    }

    .flow-step strong {
        display: block;
        color: #16202d;
        margin-bottom: 0.25rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_intelligence_data():
    history, source_mode = load_price_history(days=60)
    city_metrics = build_city_metrics(history)
    movers = build_top_movers(history)
    feed = build_event_feed(history)
    return history, city_metrics, movers, feed, source_mode


price_history, city_metrics, movers, feed, source_mode = load_intelligence_data()

city_options = city_metrics["city"].tolist()
default_city = "Mumbai" if "Mumbai" in city_options else city_options[0]

alt.themes.enable("default")

st.markdown(
    f"""
    <section class="intel-hero">
        <div class="intel-kicker">Kafka -> Materialize -> Postgres -> Streamlit</div>
        <h1 class="intel-title">City Price Intelligence</h1>
        <div class="intel-copy">
            Premium market intelligence for live city tracking, fluctuation analysis, and investment spotting.
            This dashboard is structured for a streaming architecture, with rolling trends, volatility signals,
            movers, and locality-level momentum for every available market.
        </div>
        <div class="hero-strip">
            <div class="hero-card">
                <div class="hero-label">Cities Tracked</div>
                <div class="hero-value">{len(city_metrics)}</div>
            </div>
            <div class="hero-card">
                <div class="hero-label">Tracked Listings</div>
                <div class="hero-value">{price_history['property_id'].nunique()}</div>
            </div>
            <div class="hero-card">
                <div class="hero-label">Streaming Days</div>
                <div class="hero-value">{price_history['captured_at'].nunique()}</div>
            </div>
            <div class="hero-card">
                <div class="hero-label">Data Source</div>
                <div class="hero-value">{source_mode.upper()}</div>
            </div>
        </div>
    </section>
    """,
    unsafe_allow_html=True,
)

overview_tab, city_tab, architecture_tab = st.tabs(
    ["Market Overview", "City Deep Dive", "Streaming Architecture"]
)

with overview_tab:
    filter_col1, filter_col2 = st.columns([2, 1])
    continent_filter = filter_col1.selectbox(
        "Filter by continent",
        ["All"] + sorted(city_metrics["continent"].dropna().unique().tolist()),
    )
    signal_filter = filter_col2.selectbox(
        "Market signal",
        ["All", "Heating Up", "Stable", "Cooling"],
    )

    filtered_metrics = city_metrics.copy()
    if continent_filter != "All":
        filtered_metrics = filtered_metrics[filtered_metrics["continent"] == continent_filter]
    if signal_filter != "All":
        filtered_metrics = filtered_metrics[filtered_metrics["market_signal"] == signal_filter]

    top_city = filtered_metrics.iloc[0]
    metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
    metric_col1.metric("Top investment city", top_city["city"])
    metric_col2.metric("Highest 30-day gain", f"{filtered_metrics['month_change_pct'].max():.2f}%")
    metric_col3.metric("Average volatility", f"{filtered_metrics['volatility_pct'].mean():.2f}%")
    metric_col4.metric("Average investment score", f"{filtered_metrics['investment_score'].mean():.0f}")

    compare_metric = st.selectbox(
        "Compare cities by",
        ["month_change_pct", "investment_score", "volatility_pct", "avg_price"],
        format_func=lambda value: {
            "month_change_pct": "30-day change %",
            "investment_score": "Investment score",
            "volatility_pct": "Volatility %",
            "avg_price": "Average price",
        }[value],
        key="overview_compare_metric",
    )

    interactive_col1, interactive_col2 = st.columns([1.15, 1], vertical_alignment="top")
    with interactive_col1:
        st.markdown('<div class="chart-title">Interactive City Comparison</div>', unsafe_allow_html=True)
        comparison_chart = (
            alt.Chart(filtered_metrics)
            .mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8)
            .encode(
                x=alt.X("city:N", sort="-y", title="City"),
                y=alt.Y(f"{compare_metric}:Q", title=compare_metric.replace("_", " ").title()),
                color=alt.Color(
                    "market_signal:N",
                    scale=alt.Scale(
                        domain=["Heating Up", "Stable", "Cooling"],
                        range=["#d97706", "#2563eb", "#0f766e"],
                    ),
                    title="Market signal",
                ),
                tooltip=[
                    alt.Tooltip("city:N", title="City"),
                    alt.Tooltip("country:N", title="Country"),
                    alt.Tooltip("avg_price:Q", title="Average price", format=",.0f"),
                    alt.Tooltip("week_change_pct:Q", title="7-day change %", format=".2f"),
                    alt.Tooltip("month_change_pct:Q", title="30-day change %", format=".2f"),
                    alt.Tooltip("volatility_pct:Q", title="Volatility %", format=".2f"),
                    alt.Tooltip("investment_score:Q", title="Investment score", format=".0f"),
                ],
            )
            .properties(height=360)
        )
        st.altair_chart(comparison_chart, use_container_width=True)
    with interactive_col2:
        st.markdown('<div class="chart-title">Risk vs Opportunity Map</div>', unsafe_allow_html=True)
        scatter = (
            alt.Chart(filtered_metrics)
            .mark_circle(size=180, opacity=0.88)
            .encode(
                x=alt.X("volatility_pct:Q", title="Volatility %"),
                y=alt.Y("month_change_pct:Q", title="30-day change %"),
                size=alt.Size("active_listings:Q", title="Active listings", scale=alt.Scale(range=[80, 600])),
                color=alt.Color(
                    "investment_score:Q",
                    title="Investment score",
                    scale=alt.Scale(scheme="goldred"),
                ),
                tooltip=[
                    alt.Tooltip("city:N", title="City"),
                    alt.Tooltip("avg_price:Q", title="Average price", format=",.0f"),
                    alt.Tooltip("month_change_pct:Q", title="30-day change %", format=".2f"),
                    alt.Tooltip("volatility_pct:Q", title="Volatility %", format=".2f"),
                    alt.Tooltip("investment_score:Q", title="Investment score", format=".0f"),
                ],
            )
            .properties(height=360)
        )
        st.altair_chart(scatter, use_container_width=True)

    st.markdown('<div class="panel"><div class="section-kicker">City Heatmap Cards</div></div>', unsafe_allow_html=True)
    card_cols = st.columns(3)
    for idx, (_, row) in enumerate(filtered_metrics.head(9).iterrows()):
        with card_cols[idx % 3]:
            st.markdown(
                f"""
                <div class="city-card">
                    <h4>{row['city']}</h4>
                    <div class="city-copy">{row['country']} · {row['continent']}</div>
                    <div class="city-pill-row">
                        <span class="city-pill">Signal: {row['market_signal']}</span>
                        <span class="city-pill">30D: {row['month_change_pct']:.2f}%</span>
                        <span class="city-pill">Volatility: {row['volatility_pct']:.2f}%</span>
                        <span class="city-pill">Score: {int(row['investment_score'])}</span>
                        <span class="city-pill">Listings: {int(row['active_listings'])}</span>
                    </div>
                    <div class="city-copy" style="margin-top: 0.95rem;">
                        Avg price: {row['currency']} {row['avg_price']:,.0f}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown('<div class="panel"><div class="section-kicker">City Comparison Table</div></div>', unsafe_allow_html=True)
    st.dataframe(
        filtered_metrics[
            [
                "city",
                "country",
                "avg_price",
                "week_change_pct",
                "month_change_pct",
                "volatility_pct",
                "market_signal",
                "investment_score",
                "active_listings",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )

    movers_col, feed_col = st.columns(2)
    with movers_col:
        st.markdown('<div class="panel"><div class="section-kicker">Top Gainers</div></div>', unsafe_allow_html=True)
        st.dataframe(movers.head(8), use_container_width=True, hide_index=True)
    with feed_col:
        st.markdown('<div class="panel"><div class="section-kicker">Recent Price Event Feed</div></div>', unsafe_allow_html=True)
        st.dataframe(feed, use_container_width=True, hide_index=True)

with city_tab:
    city = st.selectbox("Choose a city", city_options, index=city_options.index(default_city))
    trend_window = st.radio("Trend window", ["30 Days", "60 Days"], horizontal=True)
    city_trend = build_city_trend(price_history, city)
    if trend_window == "30 Days":
        city_trend = city_trend.tail(30)
    city_localities = build_locality_breakdown(price_history, city)
    city_row = city_metrics[city_metrics["city"] == city].iloc[0]

    metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
    metric_col1.metric("Average price", f"{city_row['currency']} {city_row['avg_price']:,.0f}")
    metric_col2.metric("7-day change", f"{city_row['week_change_pct']:.2f}%")
    metric_col3.metric("30-day change", f"{city_row['month_change_pct']:.2f}%")
    metric_col4.metric("Investment score", int(city_row["investment_score"]))

    chart_col1, chart_col2 = st.columns([1.5, 1])
    with chart_col1:
        st.markdown('<div class="panel"><div class="section-kicker">Average Price Trend</div></div>', unsafe_allow_html=True)
        trend_long = city_trend.melt(
            id_vars=["captured_at"],
            value_vars=["avg_price", "rolling_7d"],
            var_name="series",
            value_name="value",
        )
        hover = alt.selection_point(fields=["captured_at"], nearest=True, on="mouseover", empty=False)
        trend_lines = (
            alt.Chart(trend_long)
            .mark_line(strokeWidth=3)
            .encode(
                x=alt.X("captured_at:T", title="Date"),
                y=alt.Y("value:Q", title=f"{city_row['currency']} price"),
                color=alt.Color(
                    "series:N",
                    title="Series",
                    scale=alt.Scale(domain=["avg_price", "rolling_7d"], range=["#d97706", "#1d4ed8"]),
                ),
                tooltip=[
                    alt.Tooltip("captured_at:T", title="Date"),
                    alt.Tooltip("series:N", title="Series"),
                    alt.Tooltip("value:Q", title="Price", format=",.0f"),
                ],
            )
            .properties(height=360)
        )
        points = trend_lines.mark_circle(size=70).encode(opacity=alt.condition(hover, alt.value(1), alt.value(0)))
        rules = (
            alt.Chart(trend_long)
            .mark_rule(color="#94a3b8")
            .encode(x="captured_at:T")
            .transform_filter(hover)
        )
        st.altair_chart((trend_lines + points + rules).interactive(), use_container_width=True)
    with chart_col2:
        st.markdown('<div class="panel"><div class="section-kicker">Locality Momentum</div></div>', unsafe_allow_html=True)
        locality_chart = (
            alt.Chart(city_localities)
            .mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8)
            .encode(
                y=alt.Y("locality:N", sort="-x", title="Locality"),
                x=alt.X("month_change_pct:Q", title="30-day change %"),
                color=alt.Color(
                    "month_change_pct:Q",
                    scale=alt.Scale(scheme="redyellowgreen"),
                    title="30-day change %",
                ),
                tooltip=[
                    alt.Tooltip("locality:N", title="Locality"),
                    alt.Tooltip("avg_price:Q", title="Average price", format=",.0f"),
                    alt.Tooltip("listings:Q", title="Listings", format=".0f"),
                    alt.Tooltip("month_change_pct:Q", title="30-day change %", format=".2f"),
                ],
            )
            .properties(height=360)
        )
        st.altair_chart(locality_chart, use_container_width=True)

    st.markdown('<div class="panel"><div class="section-kicker">Daily Change Pulse</div></div>', unsafe_allow_html=True)
    pulse_chart = (
        alt.Chart(city_trend)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("captured_at:T", title="Date"),
            y=alt.Y("daily_change_pct:Q", title="Daily change %"),
            color=alt.condition(
                alt.datum.daily_change_pct > 0,
                alt.value("#d97706"),
                alt.value("#2563eb"),
            ),
            tooltip=[
                alt.Tooltip("captured_at:T", title="Date"),
                alt.Tooltip("daily_change_pct:Q", title="Daily change %", format=".2f"),
            ],
        )
        .properties(height=220)
    )
    st.altair_chart(pulse_chart.interactive(), use_container_width=True)

with architecture_tab:
    st.markdown('<div class="panel"><div class="section-kicker">Recommended Production Flow</div></div>', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="flow-grid">
            <div class="flow-step">
                <strong>Kafka Ingestion</strong>
                Capture listing price updates as events from broker feeds, refresh jobs, or partner APIs.
            </div>
            <div class="flow-step">
                <strong>Materialize Views</strong>
                Maintain live rolling averages, volatility windows, anomalies, and city-wise trend views in streaming SQL.
            </div>
            <div class="flow-step">
                <strong>Postgres Serving Layer</strong>
                Persist latest snapshots, alert tables, and scored market summaries for app queries and integrations.
            </div>
            <div class="flow-step">
                <strong>Streamlit Intelligence UI</strong>
                Surface city cards, market heat, event feeds, investment signals, and drill-down charts for agents.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.info(
        "This demo dashboard runs locally from deterministic listing history, but its tables and metrics are designed "
        "to map cleanly onto a Kafka + Materialize + Postgres production pipeline."
    )
