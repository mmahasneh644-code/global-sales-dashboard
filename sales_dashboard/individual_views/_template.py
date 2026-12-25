"""TEMPLATE for an individual component.

1. Copy this file and rename it, e.g. sara_ahmad.py (no underscore at the start).
2. Fill in NAME, STUDENT_ID and TITLE.
3. Write your own chart inside render().
The app finds the file by itself and adds it to the "Individual components" tab.
`df` is the sales data after the sidebar filters.
"""
import streamlit as st

NAME = "Your name"
STUDENT_ID = "Your ID"
TITLE = "Title of your view"


def render(df):
    # Add a control (st.selectbox, st.slider ...), prepare the data,
    # then draw your chart with st.plotly_chart(fig).
    st.info("Write your own view here.")
