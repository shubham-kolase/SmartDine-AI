
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go

from sklearn.linear_model import LinearRegression
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)


# Generate separate demo historical sales
def generate_demo_sales():

    rng = np.random.default_rng(42)

    dates = pd.date_range(
        end=pd.Timestamp.today().normalize()
        - pd.Timedelta(days=1),
        periods=30,
        freq="D"
    )

    days = np.arange(30)

    weekend_bonus = np.where(
        dates.dayofweek >= 5, 1000, 0
    )

    revenue = (
        2500
        + days * 75
        + weekend_bonus
        + rng.normal(0, 300, 30)
    )

    revenue = np.maximum(revenue, 0)

    return pd.DataFrame({
        "date": dates,
        "revenue": np.round(revenue, 2)
    })


# Extract numerical features
def create_features(dates, origin):

    dates = pd.to_datetime(dates)

    day_number = (dates - origin).dt.days

    is_weekend = (
        dates.dt.dayofweek >= 5
    ).astype(int)

    return pd.DataFrame({
        "day_number": day_number,
        "is_weekend": is_weekend
    })


# Train and evaluate forecasting model
def train_forecast(data):

    df = data.copy()

    df["date"] = pd.to_datetime(df["date"])
    df["revenue"] = pd.to_numeric(df["revenue"])

    df = df.sort_values("date").reset_index(drop=True)

    if len(df) < 10:
        raise ValueError(
            "At least 10 sales dates are required "
            "for model evaluation."
        )

    origin = df["date"].min()

    X = create_features(df["date"], origin)
    y = df["revenue"]

    # Chronological 80:20 split
    split = int(len(df) * 0.8)

    X_train = X.iloc[:split]
    X_test = X.iloc[split:]

    y_train = y.iloc[:split]
    y_test = y.iloc[split:]

    model = LinearRegression()

    model.fit(X_train, y_train)

    test_predictions = np.maximum(
        model.predict(X_test), 0
    )

    metrics = {
        "MAE": mean_absolute_error(
            y_test, test_predictions
        ),
        "RMSE": np.sqrt(
            mean_squared_error(
                y_test, test_predictions
            )
        ),
        "R2": r2_score(
            y_test, test_predictions
        )
    }

    # Retrain using all available data
    model.fit(X, y)

    # Generate next seven dates
    future_dates = pd.date_range(
        start=df["date"].max()
        + pd.Timedelta(days=1),
        periods=7,
        freq="D"
    )

    future_features = create_features(
        pd.Series(future_dates),
        origin
    )

    predictions = np.maximum(
        model.predict(future_features), 0
    )

    forecast = pd.DataFrame({
        "date": future_dates,
        "predicted_revenue": np.round(
            predictions, 2
        )
    })

    return forecast, metrics


# Display forecasting dashboard
def render_forecast():

    st.subheader("Seven-day revenue forecast")

    st.caption(
        "Plan ahead using historical sales trends."
    )

    mode = st.radio(
        "Select forecasting data",
        ["Demo historical sales", "Actual restaurant sales"],
        horizontal=True,
        key="forecast_mode"
    )

    if mode == "Demo historical sales":

        data = generate_demo_sales()

        st.info(
            "Demo mode: Using 30 days of synthetic "
            "sales data for model demonstration. "
            "Actual billing records are not modified."
        )

    else:

        from db import query

        records = query("""
            SELECT DATE(created) AS date,
                   SUM(total)/100.0 AS revenue
            FROM bills
            GROUP BY DATE(created)
            ORDER BY date
        """)

        data = pd.DataFrame(records)

        if len(data) < 10:
            st.warning(
                "At least 10 distinct sales dates "
                "are required to generate a forecast. "
                "Use demo mode to explore forecasting."
            )
            return

    try:

        forecast, metrics = train_forecast(data)

    except ValueError as e:

        st.warning(str(e))
        return

    total_prediction = forecast[
        "predicted_revenue"
    ].sum()

    average_prediction = forecast[
        "predicted_revenue"
    ].mean()

    peak_prediction = forecast[
        "predicted_revenue"
    ].max()

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Predicted 7-day revenue",
        f"₹{total_prediction:,.2f}"
    )

    c2.metric(
        "Average daily revenue",
        f"₹{average_prediction:,.2f}"
    )

    c3.metric(
        "Highest predicted revenue",
        f"₹{peak_prediction:,.2f}"
    )

    # Historical and future revenue chart
    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=data["date"],
            y=data["revenue"],
            mode="lines+markers",
            name="Historical revenue",
            line=dict(
                color="#0D9488",
                width=3
            )
        )
    )

    fig.add_trace(
        go.Scatter(
            x=forecast["date"],
            y=forecast["predicted_revenue"],
            mode="lines+markers",
            name="Predicted revenue",
            line=dict(
                color="#F59E0B",
                width=3,
                dash="dash"
            )
        )
    )

    fig.update_layout(
        title="Historical vs Predicted Revenue",
        xaxis_title="Date",
        yaxis_title="Revenue (INR)",
        template="plotly_white",
        hovermode="x unified",
        legend=dict(orientation="h"),
        height=420
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # Forecast table
    st.subheader("Daily revenue predictions")

    display = forecast.copy()

    display["date"] = display[
        "date"
    ].dt.strftime("%d %b %Y")

    display.columns = [
        "Date",
        "Predicted Revenue (INR)"
    ]

    st.dataframe(
        display,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        label="Download forecast CSV",
        data=forecast.to_csv(index=False),
        file_name="revenue_forecast.csv",
        mime="text/csv"
    )

    with st.expander("View historical sales data"):

        st.dataframe(
            data,
            use_container_width=True,
            hide_index=True
        )

    st.caption(
        "Forecasts are estimates, not guaranteed revenue. "
        "Demo results do not represent actual business "
        "performance."
    )


# Provide ML forecasting results to the LLM
def get_forecast_context(mode="Demo historical sales"):

    try:
        if mode == "Demo historical sales":

            data = generate_demo_sales()
            source = "Synthetic demo historical sales"

        else:

            from db import query

            records = query("""
                SELECT DATE(created) AS date,
                       SUM(total)/100.0 AS revenue
                FROM bills
                GROUP BY DATE(created)
                ORDER BY date
            """)

            data = pd.DataFrame(records)
            source = "Actual restaurant sales"

        if len(data) < 10:
            return {
                "status": "unavailable",
                "data_source": source,
                "reason": (
                    "At least 10 distinct sales dates "
                    "are required for forecasting."
                )
            }

        forecast, metrics = train_forecast(data)

        peak_index = forecast[
            "predicted_revenue"
        ].idxmax()

        peak = forecast.loc[peak_index]

        return {
            "status": "available",
            "data_source": source,
            "is_demo": mode == "Demo historical sales",

            "algorithm": "Linear Regression",

            "training_records": len(data),

            "forecast_period_days": 7,

            "total_predicted_revenue_inr": round(
                float(forecast[
                    "predicted_revenue"
                ].sum()), 2
            ),

            "average_daily_revenue_inr": round(
                float(forecast[
                    "predicted_revenue"
                ].mean()), 2
            ),

            "highest_predicted_revenue_inr": round(
                float(peak["predicted_revenue"]), 2
            ),

            "highest_revenue_date": (
                peak["date"].strftime("%Y-%m-%d")
            ),

            "model_evaluation": {
                "MAE": round(
                    float(metrics["MAE"]), 2
                ),
                "RMSE": round(
                    float(metrics["RMSE"]), 2
                ),
                "R2": round(
                    float(metrics["R2"]), 4
                )
            },

            "daily_predictions": [
                {
                    "date": row["date"].strftime(
                        "%Y-%m-%d"
                    ),
                    "predicted_revenue_inr": round(
                        float(row["predicted_revenue"]), 2
                    )
                }
                for _, row in forecast.iterrows()
            ],

            "limitations": (
                "Forecasts are estimates, not guaranteed "
                "revenue. Demo forecasts do not represent "
                "actual restaurant performance."
            )
        }

    except Exception as e:

        return {
            "status": "unavailable",
            "reason": (
                "Forecast generation failed: "
                + type(e).__name__
            )
        }
