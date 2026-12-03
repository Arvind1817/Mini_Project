
import streamlit as st
import serial
import re
import time
import pandas as pd
from datetime import datetime

st.set_page_config(
    page_title="Milk Adulteration Detection System",
    page_icon="🥛",
    layout="wide"
)

PORT = "COM5"
BAUD_RATE = 9600

st.title("🥛 Milk Adulteration Detection System")
st.caption("Real-Time Milk Quality Monitoring")

# Initialize session state
if "arduino" not in st.session_state:
    st.session_state.arduino = None

if "history" not in st.session_state:
    st.session_state.history = []

if "ph" not in st.session_state:
    st.session_state.ph = None

if "tds" not in st.session_state:
    st.session_state.tds = None

if "measuring" not in st.session_state:
    st.session_state.measuring = False

if "water_saved" not in st.session_state:
    st.session_state.water_saved = False

if "milk_saved" not in st.session_state:
    st.session_state.milk_saved = False


# Arduino connection
if st.session_state.arduino is None:
    try:
        st.session_state.arduino = serial.Serial(
            PORT,
            BAUD_RATE,
            timeout=0.1
        )

        time.sleep(2)
        st.session_state.arduino.reset_input_buffer()

        st.session_state.water_saved = False
        st.session_state.milk_saved = False
        st.session_state.measuring = False

    except serial.SerialException as e:
        st.error(f"Arduino connection failed: {e}")
        st.stop()

arduino = st.session_state.arduino

st.success(f"Arduino Connected Successfully - {PORT}")

st.caption(
    "Experimental pH estimates and uncalibrated "
    "water-based TDS estimates."
)


# Send commands to Arduino
def send_command(command):
    try:
        arduino.write(command.encode("ascii"))
        return True

    except serial.SerialException as e:
        st.error(f"Communication error: {e}")
        return False


# Reference controls
st.subheader("Reference Setup")

c1, c2 = st.columns(2)

with c1:
    if st.button(
        "Save Water Reference",
        use_container_width=True,
        disabled=False
    ):
        if send_command("W"):
            st.session_state.water_saved = True

    if st.session_state.water_saved:
        st.caption("Water reference command sent")

with c2:
    if st.button(
        "Save Milk Reference",
        use_container_width=True,
        disabled=False
    ):
        if send_command("M"):
            st.session_state.milk_saved = True

    if st.session_state.milk_saved:
        st.caption("Milk reference command sent")


# Measurement controls
st.subheader("Measurement Controls")

c3, c4, c5 = st.columns(3)

with c3:
    if st.button(
        "▶ Start Measurement",
        use_container_width=True,
        disabled=st.session_state.measuring
    ):
        if send_command("S"):
            st.session_state.measuring = True
            st.rerun()

with c4:
    if st.button(
        "■ Stop Measurement",
        use_container_width=True,
        disabled=not st.session_state.measuring
    ):
        if send_command("X"):
            st.session_state.measuring = False
            st.session_state.ph = None
            st.session_state.tds = None
            st.rerun()

with c5:
    if st.button(
        "Clear History",
        use_container_width=True
    ):
        st.session_state.history = []


# Match Arduino output format
pattern = re.compile(
    r"pH:\s*(N/A|-?\d+(?:\.\d+)?)"
    r"\s*\|\s*TDS:\s*"
    r"(N/A|-?\d+(?:\.\d+)?)"
    r"(?:\s*ppm)?"
)


# Live dashboard refresh
@st.fragment(run_every=1)
def live_dashboard():

    try:
        # Read available Arduino data
        for _ in range(30):

            if not arduino.in_waiting:
                break

            line = arduino.readline().decode(
                "utf-8",
                errors="ignore"
            ).strip()

            match = pattern.fullmatch(line)

            if match:
                ph_text, tds_text = match.groups()

                ph = (
                    None if ph_text == "N/A"
                    else float(ph_text)
                )

                tds = (
                    None if tds_text == "N/A"
                    else float(tds_text)
                )

                if st.session_state.measuring:
                    st.session_state.ph = ph
                    st.session_state.tds = tds

                    if ph is not None or tds is not None:
                        st.session_state.history.append({
                            "Time": datetime.now(),
                            "pH": ph,
                            "TDS": tds
                        })

        # Limit stored readings
        st.session_state.history = (
            st.session_state.history[-1000:]
        )

    except serial.SerialException as e:
        st.error(f"Arduino disconnected: {e}")
        st.session_state.ph = None
        st.session_state.tds = None

    # Current measurement status
    if st.session_state.measuring:
        st.info("Measurement Mode")
    else:
        st.info("Idle Mode - Ready for Testing")

    # Display pH and TDS values
    col1, col2 = st.columns(2)

    ph = st.session_state.ph
    tds = st.session_state.tds

    col1.metric(
        "pH Value",
        "N/A" if ph is None else f"{ph:.2f}"
    )

    col2.metric(
        "TDS Value",
        "N/A" if tds is None else f"{tds:.1f} ppm"
    )

    # Check for missing pH during measurement
    if st.session_state.measuring and ph is None:
        st.warning(
            "Waiting for valid pH readings. "
            "If this continues, stop measurement "
            "and record both references again."
        )

    # Live graphs
    st.subheader("Live Sensor Monitoring")

    if st.session_state.history:

        df = pd.DataFrame(
            st.session_state.history
        )

        graph1, graph2 = st.columns(2)

        # pH graph
        with graph1:
            st.markdown("**pH Monitoring**")

            ph_data = df.dropna(subset=["pH"])

            if not ph_data.empty:
                st.line_chart(
                    ph_data.set_index("Time")["pH"]
                )
            else:
                st.warning(
                    "Waiting for valid pH readings"
                )

        # TDS graph
        with graph2:
            st.markdown("**TDS Monitoring**")

            tds_data = df.dropna(subset=["TDS"])

            if not tds_data.empty:
                st.line_chart(
                    tds_data.set_index("Time")["TDS"]
                )
            else:
                st.warning(
                    "Waiting for valid TDS readings"
                )

        # Measurement history
        st.subheader("Measurement History")

        st.dataframe(
            df.tail(20),
            use_container_width=True,
            hide_index=True
        )

        # Download CSV report
        st.download_button(
            "Download Readings (CSV)",
            df.to_csv(index=False),
            file_name="milk_readings.csv",
            mime="text/csv"
        )

    else:
        st.caption(
            "Waiting for real sensor readings..."
        )


live_dashboard()
