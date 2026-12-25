"""Individual component: discount simulator.

Question: if we cut prices, which products still make more profit?
`df` is the sales data after the sidebar filters.
"""
import plotly.graph_objects as go
import streamlit as st

NAME = "Mohammad Al-Mahasneh"
STUDENT_ID = "202020208"
TITLE = "Discount simulator: which products can afford a price cut?"

GAIN, LOSS = "#2A78D6", "#C2540A"


def render(df):
    # 1) Two controls: how big is the discount, and how many more units it sells
    left, right = st.columns(2)
    discount = left.slider("Discount on the unit price (%)", 0, 30, 10, key="mm_discount") / 100
    growth = right.slider("Expected increase in units sold (%)", 0, 150, 30, 5, key="mm_growth") / 100

    # 2) Current revenue, cost and profit of every item type
    g = df.groupby("Item Type")[["Total Revenue", "Total Cost", "Total Profit"]].sum()
    g["Margin"] = g["Total Profit"] / g["Total Revenue"]

    # 3) New profit: revenue changes with price AND units, cost changes with units only
    new_revenue = g["Total Revenue"] * (1 - discount) * (1 + growth)
    new_cost = g["Total Cost"] * (1 + growth)
    g["Change"] = ((new_revenue - new_cost) - g["Total Profit"]).round(2)

    # 4) Break-even: extra units needed just to keep today's profit
    #    = margin / (margin - discount) - 1   (impossible if discount >= margin)
    g["Needed"] = [
        f"{m / (m - discount) - 1:.1%}" if m > discount else "Not possible" for m in g["Margin"]
    ]
    g = g.sort_values("Change")

    # 5) Summary numbers
    a, b, c = st.columns(3)
    a.metric("Current profit", f"${g['Total Profit'].sum() / 1e6:,.1f}M")
    b.metric("Simulated profit", f"${(g['Total Profit'] + g['Change']).sum() / 1e6:,.1f}M",
             f"{g['Change'].sum() / 1e6:,.1f}M")
    c.metric("Item types that gain", f"{(g['Change'] > 0).sum()} of {len(g)}")

    # 6) Chart: blue = profit goes up, orange = profit goes down
    fig = go.Figure(go.Bar(
        x=g["Change"], y=g.index, orientation="h",
        marker=dict(color=[GAIN if x > 0 else LOSS for x in g["Change"]], cornerradius=4),
        text=[f"{'+' if x > 0 else '-' if x < 0 else ''}${abs(x) / 1e6:,.1f}M" for x in g["Change"]],
        textposition="outside", cliponaxis=False,
        customdata=g[["Margin", "Needed"]],
        hovertemplate="<b>%{y}</b><br>Profit change: %{text}<br>Current margin: %{customdata[0]:.1%}"
                      "<br>Extra units needed to break even: %{customdata[1]}<extra></extra>"))
    limit = max(g["Change"].abs().max(), 1) * 1.25
    fig.update_layout(
        title=f"Change in profit by item type - {NAME} ({STUDENT_ID})",
        height=460, margin=dict(l=10, r=10, t=50, b=10), bargap=0.3,
        plot_bgcolor="white", paper_bgcolor="white", font=dict(color="#57534E", size=13))
    fig.update_xaxes(range=[-limit, limit], tickformat="$~s", gridcolor="#EEEAE6",
                     zeroline=True, zerolinecolor="#A8A29E", title="Change in total profit")
    st.plotly_chart(fig, key="mm_chart")
    st.caption("Blue: profit rises. Orange: profit falls. This is a simulation: the increase in units "
               "is an assumption set by the slider, the same for every item type.")

    # 7) Break-even table
    table = g.sort_values("Margin", ascending=False)[["Margin", "Needed"]].reset_index()
    table["Margin"] = table["Margin"].map("{:.1%}".format)
    st.dataframe(table.rename(columns={"Margin": "Current margin",
                                       "Needed": "Extra units needed to break even"}),
                 hide_index=True)
