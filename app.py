
import streamlit as st
import pandas as pd

from datetime import datetime
from zoneinfo import ZoneInfo

from heatmap import create_heatmap
from sunburst import create_sunburst
from radar import create_radar
from calendar_heatmap import create_calendar_heatmap
from hexbin import create_hexbin
from streamgraph import create_streamgraph


st.set_page_config(
    page_title="Google Play Store Analytics",
    page_icon="📊",
    layout="wide"
)

st.title("Google Play Store Analytics Dashboard")

st.markdown(
    "Interactive analysis of Google Play Store applications "
    "using data mining and visualization."
)

current_time = datetime.now(
    ZoneInfo("Asia/Kolkata")
).time()


# CATEGORY PERFORMANCE RANKINGS

st.subheader("Category Performance Rankings")

try:
    ranking_df = pd.read_csv(
        "dataset/category_ranking.csv",
        index_col=0
    )

    if "Composite_Score" in ranking_df.columns:

        top_three = ranking_df.nlargest(
            3, "Composite_Score"
        )

        bottom_three = ranking_df.nsmallest(
            3, "Composite_Score"
        )

        col1, col2 = st.columns(2, gap="medium")

        with col1:
            st.markdown("### Top 3 Categories")
            st.dataframe(
                top_three,
                use_container_width=True,
                height=180
            )

        with col2:
            st.markdown("### Bottom 3 Categories")
            st.dataframe(
                bottom_three,
                use_container_width=True,
                height=180
            )

    else:
        st.warning("Composite_Score column is missing.")

except FileNotFoundError:
    st.warning("Category ranking file not found.")


st.divider()


# TASK 1: INTERACTIVE CLUSTERED HEATMAP

st.header("Task 1: Interactive Clustered Heatmap")

start_time_1 = datetime.strptime(
    "15:00", "%H:%M"
).time()

end_time_1 = datetime.strptime(
    "17:00", "%H:%M"
).time()

if start_time_1 <= current_time < end_time_1:

    mode = st.selectbox(
        "Select Heatmap Data",
        ["Normalized", "Raw"]
    )

    heatmap_fig = create_heatmap(mode)

    st.plotly_chart(
        heatmap_fig,
        use_container_width=True,
        config={
            "responsive": True,
            "displaylogo": False
        }
    )

else:
    st.info(
        "The Interactive Clustered Heatmap is available "
        "between 3 PM and 5 PM IST."
    )

st.divider()


# TASK 2: INTERACTIVE HIERARCHICAL SUNBURST CHART

st.header("Task 2: Interactive Hierarchical Sunburst Chart")

start_time_2 = datetime.strptime(
    "18:00", "%H:%M"
).time()

end_time_2 = datetime.strptime(
    "20:00", "%H:%M"
).time()

if start_time_2 <= current_time < end_time_2:

    try:
        sunburst_fig = create_sunburst()

        # Display the figure if the function returns one.
        # If the function already displays it internally,
        # it will return None and will not be displayed twice.

        if sunburst_fig is not None:
            st.plotly_chart(
                sunburst_fig,
                use_container_width=True,
                config={
                    "responsive": True,
                    "displaylogo": False
                }
            )

    except Exception as e:
        st.error(f"Unable to display Task 2: {e}")

else:
    st.info(
        "The Hierarchical Sunburst Chart is available "
        "between 6 PM and 8 PM IST."
    )

st.divider()


# TASK 3: INTERACTIVE FREE VS PAID RADAR CHART

st.header("Task 3: Interactive Free vs Paid Radar Chart")

start_time_3 = datetime.strptime(
    "13:00", "%H:%M"
).time()

end_time_3 = datetime.strptime(
    "14:00", "%H:%M"
).time()

if start_time_3 <= current_time < end_time_3:

    df = pd.read_csv(
        "dataset/cleaned_googleplaystore.csv"
    )

    create_radar(df)

else:
    st.info(
        "The Free vs Paid Radar Chart is available "
        "between 1 PM and 2 PM IST."
    )

st.divider()


# TASK 4: INTERACTIVE CALENDAR HEATMAP

st.header("Task 4: Interactive Calendar Heatmap")

start_time_4 = datetime.strptime(
    "18:00", "%H:%M"
).time()

end_time_4 = datetime.strptime(
    "21:00", "%H:%M"
).time()

if start_time_4 <= current_time < end_time_4:

    df = pd.read_csv(
        "dataset/cleaned_googleplaystore.csv"
    )

    create_calendar_heatmap(df)

else:
    st.info(
        "The Calendar Heatmap is available "
        "between 6 PM and 9 PM IST."
    )

st.divider()


# TASK 5: INTERACTIVE HEXBIN DENSITY CHART

st.header("Task 5: Interactive Hexbin Density Chart")

start_time_5 = datetime.strptime(
    "17:00", "%H:%M"
).time()

end_time_5 = datetime.strptime(
    "19:00", "%H:%M"
).time()

if start_time_5 <= current_time < end_time_5:

    df = pd.read_csv(
        "dataset/cleaned_googleplaystore.csv"
    )

    create_hexbin(df)

else:
    st.info(
        "The Hexbin Density Chart is available "
        "between 5 PM and 7 PM IST."
    )

st.divider()

st.caption(
    "Google Play Store Data Mining and Visualization Project"
)


# TASK 6: INTERACTIVE STREAMGRAPH

st.header("Task 6: Interactive Streamgraph")

start_time_6 = datetime.strptime(
    "16:00", "%H:%M"
).time()

end_time_6 = datetime.strptime(
    "18:00", "%H:%M"
).time()

if start_time_6 <= current_time < end_time_6:

    df = pd.read_csv(
        "dataset/cleaned_googleplaystore.csv"
    )

    create_streamgraph(df)

else:
    st.info(
        "The Interactive Streamgraph is available "
        "between 4 PM and 6 PM IST."
    )

st.divider()

