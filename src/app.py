import json
import os
import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(
    page_title="PlanSync AI - Smart Timetable Generator",
    page_icon="📅",
    layout="wide",
)

st.sidebar.header("Configuration")
api_key_input = st.sidebar.text_input(
    "Enter Gemini API Key",
    type="password",
    value=os.environ.get("GEMINI_API_KEY", ""),
)
st.sidebar.markdown("---")
st.sidebar.markdown("**Problem ID C20:** Timetable & Study Plan Generator")
st.sidebar.markdown("**Team ID:** PE-B49-60 | **Batch:** B49-64")

st.title("PlanSync AI: Intelligent Timetable & Study Plan Generator")
st.markdown(
    "Generate a constraint-compliant, day-wise study timetable from your subjects, exam dates, and available daily study hours."
)

SYSTEM_INSTRUCTION = """You are PlanSync AI, an academic scheduling assistant for university students. Generate a realistic, non-overlapping, day-wise study timetable based on the student's subjects, exam dates, and available daily study hours.

STRICT RULES:
1. ZERO OVERLAPS: No two study sessions on the same day may share or overlap time windows.
2. STRICT DAILY HOUR CAP: The sum of all slot durations on any single day MUST NOT exceed the user's Available Daily Hours. If available hours are tight (e.g., 1-2 hours), schedule compact revision blocks that fit strictly within the limit.
3. STANDARDIZED TIME FORMAT: Every slot's "time" field MUST use 24-hour "HH:MM - HH:MM" format (for example, "09:00 - 10:30"). Never output null, "TBD", or missing timestamps.
4. DEADLINE & COGNITIVE BALANCE: Allocate more slots to subjects with earlier exam dates and alternate heavy technical problem-solving with lighter review/active recall sessions.
5. JSON ONLY: Return ONLY valid JSON matching the requested schema with keys: student_name, total_days, and daily_schedule (list of objects with day, date, and slots containing time, subject, topic, activity_type)."""

with st.form("study_form"):
    col1, col2 = st.columns(2)
    with col1:
        # Synthetic default name (no real personal data in live demo)
        student_name = st.text_input("Student Name", "Student_01")
        subjects = st.text_area(
            "Subjects & Topics",
            "Data Structures (Graphs, DP), Algorithms (Sorting, Greedy), Operating Systems (Processes, Threads)",
        )
    with col2:
        exam_dates = st.text_input(
            "Exam Dates / Timeline", "Data Structures: Dec 10, OS: Dec 14"
        )
        daily_hours = st.number_input(
            "Available Study Hours Per Day",
            min_value=0.0,
            max_value=16.0,
            value=4.0,
            step=0.5,
        )

    submitted = st.form_submit_button("Generate Constraint-Compliant Timetable")

if submitted:
    # Pre-call Python guardrails (fixes Milestone 2 invalid-input failures)
    if not api_key_input.strip():
        st.warning("Please enter your Google Gemini API Key in the sidebar.")
        st.stop()
    if not subjects.strip():
        st.warning("Please enter at least one subject and topic before generating a schedule.")
        st.stop()
    if daily_hours <= 0:
        st.warning("Available daily study hours must be greater than 0.")
        st.stop()

    try:
        client = genai.Client(api_key=api_key_input.strip())

        prompt = (
            f"Student Name: {student_name.strip() or 'Student_01'}\n"
            f"Subjects & Topics: {subjects.strip()}\n"
            f"Exam Timeline: {exam_dates.strip() or 'Not specified'}\n"
            f"Available Daily Hours: {daily_hours} hours/day\n"
            f"Generate a 3-day structured study schedule strictly obeying the {daily_hours} hour/day cap."
        )

        with st.spinner("Generating constraint-compliant timetable..."):
            response = client.models.generate_content(
                model="gemini-3.8-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    response_mime_type="application/json",
                    temperature=0.2,
                ),
            )

        plan_data = json.loads(response.text)
        st.success("Study Plan Generated Successfully!")

        schedule_list = plan_data.get("daily_schedule") or plan_data.get("schedule", [])
        for day_item in schedule_list:
            day_num = day_item.get("day") or day_item.get("day_number", 1)
            day_date = day_item.get("date") or day_item.get("focus", "Study Day")

            with st.expander(f"Day {day_num} ({day_date})", expanded=True):
                slots = day_item.get("slots") or day_item.get("sessions", [])
                table_data = []
                for s in slots:
                    # Safe timestamp parsing to prevent 'None - None'
                    slot_time = s.get("time") or (
                        f"{s.get('start_time')} - {s.get('end_time')}"
                        if s.get("start_time") and s.get("end_time")
                        else "09:00 - 10:00"
                    )
                    table_data.append({
                        "Time Slot": slot_time,
                        "Subject": s.get("subject", "-"),
                        "Topic": s.get("topic", "-"),
                        "Activity Type": s.get("activity_type") or s.get("session_type", "Study"),
                    })

                if table_data:
                    st.table(table_data)
                else:
                    st.info("No sessions returned for this day.")

    except Exception as e:
        st.error(f"An error occurred during generation: {e}")