# Global Sales Dashboard (Stage 2)

Interactive Streamlit + Plotly app on the Stage 1 global sales dataset.

## Run it on your computer
    pip install -r requirements.txt
    streamlit run app.py

## Put it online (Streamlit Community Cloud, free)
1. Create a public GitHub repository and upload everything in this folder, including `.streamlit`.
2. Open https://share.streamlit.io and sign in with GitHub.
3. Create an app, choose the repository, and set the main file to `app.py`.
4. Deploy, then open the public link in a private window to check that it works for others.

## Before submitting
- Add team names and IDs to `TEAM` at the top of `app.py`.
- Each student copies `individual_views/_template.py`, renames it and writes their own view in it.

## Files
| File | Purpose |
|---|---|
| `app.py` | Layout, filters and charts |
| `data_prep.py` | Loading and cleaning the data |
| `individual_views/` | One file per student |
| `data/` | Raw dataset from Stage 1 |

## Stage 1 charts converted to interactive versions
Revenue by item type, profit per year, units vs revenue, profit distribution, profit by channel.
