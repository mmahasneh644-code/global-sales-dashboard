"""Global Sales Dashboard - Stage 2 interactive app (Streamlit + Plotly)."""
import importlib.util
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from data_prep import load_clean_data

# Fill this in: [("Full name", "ID"), ...]
TEAM = [("Mohammad Al-Mahasneh", "202020208")]  # add the other members here

ORANGE, BLUE, GRAY, INK, GRID = "#C2540A", "#2A78D6", "#D6D3D1", "#57534E", "#EEEAE6"
ORANGE_SCALE = ["#FDE8D7", "#F7B27A", "#E37A2C", "#C2540A", "#7A3206"]
METRICS = {
    "Total Revenue": "Total Revenue",
    "Total Profit": "Total Profit",
    "Units Sold": "Units Sold",
}

st.set_page_config(page_title="Global Sales Dashboard", page_icon="📦", layout="wide")


@st.cache_data
def get_data(method):
    return load_clean_data(method)


def short(value, money=True):
    """1234567 -> $1.2M"""
    sign, value = ("-" if value < 0 else ""), abs(value)
    for limit, suffix in [(1e9, "B"), (1e6, "M"), (1e3, "K")]:
        if value >= limit:
            return f"{sign}{'$' if money else ''}{value / limit:.{2 if suffix == 'B' else 1}f}{suffix}"
    return f"{sign}{'$' if money else ''}{value:,.0f}"


def style(fig, height=380):
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=10, b=10), font=dict(color=INK, size=13),
        plot_bgcolor="white", paper_bgcolor="white", showlegend=False,
        hoverlabel=dict(bgcolor="white", font_color="#292524"), dragmode=False,
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig


def clicked(key, field):
    """Values the user clicked on a chart (empty list = nothing selected)."""
    state = st.session_state.get(key)
    points = state["selection"]["points"] if state else []
    return sorted({p[field] for p in points if p.get(field) is not None})


# ------------------------------------------------------------------ sidebar
if "reset" not in st.session_state:
    st.session_state.reset = 0
v = st.session_state.reset  # changing the keys clears every filter and click

with st.sidebar:
    st.header("Filters")
    method = st.radio(
        "Data cleaning", ["recalculated", "stage1"], key=f"method{v}",
        format_func={"recalculated": "Recalculated values",
                     "stage1": "Same as Stage 1 (median)"}.get,
        help="See the Data tab for the difference.",
    )
    data = get_data(method)
    years = st.slider("Order year", 2010, 2018, (2010, 2018), key=f"year{v}")
    regions = st.multiselect("Region", sorted(data["Region"].unique()), key=f"region{v}",
                             placeholder="All regions")
    items = st.multiselect("Item type", sorted(data["Item Type"].unique()), key=f"item{v}",
                           placeholder="All item types")
    channel = st.radio("Sales channel", ["All", "Online", "Offline"], horizontal=True,
                       key=f"channel{v}")
    priorities = st.multiselect(
        "Order priority",
        [p for p in ["Critical", "High", "Medium", "Low", "Not recorded"]
         if p in set(data["Order Priority"])],
        key=f"priority{v}", placeholder="All priorities")
    if st.button("Reset everything", width="stretch"):
        st.session_state.reset += 1
        st.rerun()

df = data[data["Order Year"].between(*years)]
if regions:
    df = df[df["Region"].isin(regions)]
if items:
    df = df[df["Item Type"].isin(items)]
if channel != "All":
    df = df[df["Sales Channel"] == channel]
if priorities:
    df = df[df["Order Priority"].isin(priorities)]

# ------------------------------------------------------------------- header
st.title("Global Sales Dashboard")
if TEAM:
    st.caption("Team: " + " · ".join(f"{name} ({sid})" for name, sid in TEAM))
if df.empty:
    st.warning("No orders match these filters. Remove one or press Reset everything.")
    st.stop()

tab_overview, tab_orders, tab_own, tab_data = st.tabs(
    ["Overview", "Order analysis", "Individual components", "Data"])

# ----------------------------------------------------------------- overview
with tab_overview:
    MAP, BAR, LINE = f"map{v}", f"bar{v}", f"line{v}"
    pick_country = clicked(MAP, "location")
    pick_item = clicked(BAR, "y")
    pick_year = [int(y) for y in clicked(LINE, "x")]

    def linked(skip=None):
        """Data filtered by clicks on the other charts."""
        out = df
        if pick_country and skip != "map":
            out = out[out["ISO3"].isin(pick_country)]
        if pick_item and skip != "bar":
            out = out[out["Item Type"].isin(pick_item)]
        if pick_year and skip != "line":
            out = out[out["Order Year"].isin(pick_year)]
        return out

    now = linked()
    left, right = st.columns([1, 2], vertical_alignment="bottom")
    metric = left.selectbox("Measure shown in the charts", list(METRICS), key=f"metric{v}")
    money = metric != "Units Sold"
    names = data.drop_duplicates("ISO3").set_index("ISO3")["Country"]
    picks = [names[c] for c in pick_country] + pick_item + [str(y) for y in pick_year]
    right.markdown(
        f"**Selected by click:** {', '.join(picks)}" if picks else
        "Click a country, a bar or a year to filter the other charts. "
        "Double-click an empty area to clear.")

    k = st.columns(4)
    k[0].metric("Total revenue", short(now["Total Revenue"].sum()))
    k[1].metric("Total profit", short(now["Total Profit"].sum()))
    revenue = now["Total Revenue"].sum()
    k[2].metric("Profit margin", f"{now['Total Profit'].sum() / revenue:.1%}" if revenue else "–")
    k[3].metric("Orders", f"{len(now):,}")

    st.subheader(f"{metric} by country")
    g = linked("map").groupby(["ISO3", "Country"], as_index=False).agg(
        value=(metric, "sum"), orders=("Order ID", "count"))
    fig = go.Figure(go.Choropleth(
        locations=g["ISO3"], z=g["value"], colorscale=ORANGE_SCALE, marker_line_color="white",
        customdata=np.stack([g["Country"], [short(x, money) for x in g["value"]], g["orders"]], -1),
        hovertemplate="<b>%{customdata[0]}</b><br>" + metric +
                      ": %{customdata[1]}<br>Orders: %{customdata[2]}<extra></extra>",
        colorbar=dict(thickness=12, len=0.7, tickformat="$~s" if money else "~s"),
        unselected=dict(marker_opacity=0.35)))
    fig.update_geos(showframe=False, showcoastlines=False, landcolor="#F5F2EF", showland=True,
                    showcountries=True, countrycolor="#E3DED9",
                    projection_type="natural earth", lataxis_range=[-56, 80])
    st.plotly_chart(style(fig, 430), key=MAP, on_select="rerun", selection_mode="points",
                    config={"scrollZoom": False})

    c1, c2 = st.columns(2)
    with c1:
        st.subheader(f"{metric} by item type")
        g = linked("bar").groupby("Item Type")[metric].sum().sort_values()
        fig = go.Figure(go.Bar(
            x=g.values, y=g.index, orientation="h", marker=dict(color=ORANGE, cornerradius=4),
            text=[short(x, money) for x in g.values], textposition="outside", cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>" + metric + ": %{text}<extra></extra>",
            unselected=dict(marker_opacity=0.3)))
        fig.update_xaxes(visible=False, range=[0, g.max() * 1.18])
        fig.update_layout(bargap=0.3)
        style(fig).update_yaxes(showgrid=False)
        st.plotly_chart(fig, key=BAR, on_select="rerun", selection_mode="points")
    with c2:
        st.subheader(f"{metric} per year")
        g = linked("line").groupby("Order Year")[metric].sum()
        g = g.reindex(range(years[0], years[1] + 1), fill_value=0)  # years without orders = 0
        fig = go.Figure(go.Scatter(
            x=g.index, y=g.values, mode="lines+markers", line=dict(color=ORANGE, width=2),
            marker=dict(size=11, line=dict(color="white", width=2)),
            customdata=[short(x, money) for x in g.values],
            hovertemplate="<b>%{x}</b><br>" + metric + ": %{customdata}<extra></extra>",
            unselected=dict(marker_opacity=0.3)))
        fig.update_xaxes(dtick=1, showgrid=False)
        fig.update_yaxes(tickformat="$~s" if money else "~s", rangemode="tozero")
        st.plotly_chart(style(fig), key=LINE, on_select="rerun", selection_mode="points")
        if years[1] == 2018:
            st.caption("2018 covers orders up to 20 March only, so its total is not a real drop.")

# ----------------------------------------------------------- order analysis
with tab_orders:
    st.subheader("Units sold and revenue per order")
    a, b = st.columns([1, 2], vertical_alignment="bottom")
    focus = a.selectbox("Highlight an item type", ["None"] + sorted(df["Item Type"].unique()),
                        key=f"focus{v}")
    b.markdown("Drag a box over the points to analyse only those orders in the charts below.")
    SCATTER = f"scatter{v}"
    fig = go.Figure()
    # The first trace always holds every order, so a selected point maps to a row of df
    order = df.assign(hot=(df["Item Type"] == focus) if focus != "None" else True)
    fig.add_trace(go.Scatter(
        x=order["Units Sold"], y=order["Total Revenue"], mode="markers",
        marker=dict(size=8, color=np.where(order["hot"], ORANGE, GRAY),
                    opacity=np.where(order["hot"], 0.7, 0.45), line=dict(color="white", width=0.5)),
        customdata=order[["Order ID", "Item Type", "Country", "Total Profit"]],
        hovertemplate="<b>%{customdata[1]}</b>, %{customdata[2]}<br>Units: %{x:,}"
                      "<br>Revenue: $%{y:,.0f}<br>Profit: $%{customdata[3]:,.0f}<extra></extra>"))
    fit = order[order["hot"]]
    if fit["Units Sold"].nunique() > 1:
        slope, start = np.polyfit(fit["Units Sold"], fit["Total Revenue"], 1)
        xs = np.array([fit["Units Sold"].min(), fit["Units Sold"].max()])
        fig.add_trace(go.Scatter(x=xs, y=slope * xs + start, mode="lines", hoverinfo="skip",
                                 line=dict(color="#292524", width=2, dash="dash")))
    style(fig, 440).update_layout(dragmode="select")
    fig.update_xaxes(title="Units sold")
    fig.update_yaxes(title="Total revenue", tickformat="$~s")
    event = st.plotly_chart(fig, key=SCATTER, on_select="rerun", selection_mode="box")
    st.caption("Dashed line: linear trend of the highlighted orders.")
    ids = {p["customdata"][0] for p in event["selection"]["points"] if p.get("customdata")}
    chosen = df[df["Order ID"].isin(ids)] if ids else df
    st.markdown(f"**{len(chosen):,} orders** {'selected' if ids else '(all filtered orders)'}"
                f" · average profit **{short(chosen['Total Profit'].mean())}**"
                f" · median **{short(chosen['Total Profit'].median())}**")

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Distribution of profit per order")
        bins = st.slider("Number of bins", 10, 60, 35, 5, key=f"bins{v}")
        counts, edges = np.histogram(chosen["Total Profit"], bins=bins)
        fig = go.Figure(go.Bar(
            x=(edges[:-1] + edges[1:]) / 2, y=counts, width=np.diff(edges) * 0.94, marker_color=ORANGE,
            customdata=[f"{short(l)} to {short(h)}" for l, h in zip(edges[:-1], edges[1:])],
            hovertemplate="Profit %{customdata}<br>Orders: %{y}<extra></extra>"))
        fig.update_xaxes(title="Profit per order", tickformat="$~s")
        fig.update_yaxes(title="Orders")
        st.plotly_chart(style(fig), key=f"hist{v}")
    with c2:
        st.subheader("Profit by group")
        by = st.selectbox("Compare by", ["Sales Channel", "Order Priority", "Region"], key=f"by{v}")
        fig = go.Figure()
        groups = chosen.groupby(by)["Total Profit"].median().sort_values().index
        for name in groups:
            color = {"Online": BLUE}.get(name, ORANGE)
            fig.add_trace(go.Box(x=chosen.loc[chosen[by] == name, "Total Profit"], name=name,
                                 marker_color=color, line_width=2, boxmean=True))
        fig.update_xaxes(title="Profit per order (dashed line = average)", tickformat="$~s")
        st.plotly_chart(style(fig), key=f"box{v}")

    st.subheader("Region and item type")
    how = st.radio("Show", ["Total Profit", "Total Revenue", "Orders"], horizontal=True, key=f"heat{v}")
    if how == "Orders":
        pivot = chosen.pivot_table(index="Region", columns="Item Type", values="Order ID", aggfunc="count")
    else:
        pivot = chosen.pivot_table(index="Region", columns="Item Type", values=how, aggfunc="sum")
    label = [["" if np.isnan(x) else short(x, how != "Orders") for x in row]
             for row in pivot.to_numpy(dtype=float)]
    fig = go.Figure(go.Heatmap(
        z=pivot.to_numpy(dtype=float), x=pivot.columns, y=pivot.index, text=label, texttemplate="%{text}",
        colorscale=ORANGE_SCALE, xgap=2, ygap=2, showscale=False,
        hovertemplate="<b>%{y}</b><br>%{x}: %{text}<extra></extra>"))
    st.plotly_chart(style(fig, 400), key=f"heatmap{v}")

# ---------------------------------------------------- individual components
with tab_own:
    files = sorted(p for p in (Path(__file__).parent / "individual_views").glob("*.py")
                   if not p.name.startswith("_"))
    if not files:
        st.info("No individual components yet. Copy individual_views/_template.py to add one.")
    for path in files:
        spec = importlib.util.spec_from_file_location(f"individual_{path.stem}", path)
        view = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(view)
        st.subheader(view.TITLE)
        st.caption(f"Built by {view.NAME} · ID {view.STUDENT_ID}")
        view.render(df)
        st.divider()

# --------------------------------------------------------------------- data
with tab_data:
    st.subheader("Filtered orders")
    table = df.drop(columns=["ISO3"]).sort_values("Order Date", ascending=False)
    st.dataframe(table, hide_index=True, column_config={
        "Order ID": st.column_config.NumberColumn(format="%d"),
        "Order Year": st.column_config.NumberColumn(format="%d"),
        "Order Date": st.column_config.DateColumn(), "Ship Date": st.column_config.DateColumn(),
        "Profit Margin": st.column_config.NumberColumn(format="percent"),
        **{c: st.column_config.NumberColumn(format="dollar")
           for c in ["Unit Price", "Unit Cost", "Total Revenue", "Total Cost", "Total Profit"]}})
    st.download_button("Download as CSV", table.to_csv(index=False).encode("utf-8-sig"),
                       "sales_filtered.csv", "text/csv")
    st.subheader("How the data was cleaned")
    st.markdown("""
Both methods fix the text, dates and number types, and remove duplicate rows.

| Problem | Recalculated values | Same as Stage 1 |
|---|---|---|
| Missing or negative unit price | Fixed price of the item type | Median price |
| Missing or impossible units sold | Total cost ÷ unit cost | Median units |
| Missing profit | Revenue − cost | Median profit |
| Revenue 1.5 times too high (20 rows) | Units × price | Not changed |
| Same order twice with a different revenue (2 orders) | One copy kept | Both kept |
| Missing priority | Shown as "Not recorded" | "Medium" |
| Missing ship date | Left empty | Order date |
""")
