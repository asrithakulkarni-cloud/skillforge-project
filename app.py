import sqlite3
from datetime import date, datetime
import pandas as pd
import plotly.express as px
import streamlit as st

DB_NAME = "skillforge.db"

st.set_page_config(
    page_title="SkillForge | Personal Skill Growth Tracker",
    page_icon="🚀",
    layout="wide",
)

# ---------- Database ----------
def get_connection():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                category TEXT NOT NULL,
                target_hours REAL NOT NULL DEFAULT 20,
                progress INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS practice_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                skill_id INTEGER NOT NULL,
                practice_date TEXT NOT NULL,
                hours REAL NOT NULL,
                notes TEXT,
                FOREIGN KEY (skill_id) REFERENCES skills(id)
            )
        """)

def load_skills():
    with get_connection() as conn:
        return pd.read_sql_query(
            "SELECT id, name, category, target_hours, progress, created_at FROM skills ORDER BY name",
            conn,
        )

def load_logs():
    with get_connection() as conn:
        return pd.read_sql_query("""
            SELECT practice_logs.id, skills.name AS skill, practice_logs.practice_date,
                   practice_logs.hours, practice_logs.notes
            FROM practice_logs
            JOIN skills ON skills.id = practice_logs.skill_id
            ORDER BY practice_logs.practice_date DESC, practice_logs.id DESC
        """, conn)

initialize_database()

# ---------- Styling ----------
st.markdown("""
<style>
    .main { background-color: #f7f9fc; }
    .hero {
        padding: 1.4rem 1.6rem;
        border-radius: 18px;
        background: linear-gradient(120deg, #172554, #2563eb);
        color: white;
        margin-bottom: 1.2rem;
    }
    .hero h1 { color: white; margin-bottom: .25rem; }
    .hero p { color: #e0e7ff; margin-bottom: 0; }
    div[data-testid="stMetric"] {
        background: white;
        border: 1px solid #e5e7eb;
        padding: 16px;
        border-radius: 14px;
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>🚀 SkillForge</h1>
  <p>Your personal space to set learning goals, build habits, and measure your growth.</p>
</div>
""", unsafe_allow_html=True)

skills_df = load_skills()
logs_df = load_logs()

# ---------- Sidebar ----------
st.sidebar.title("SkillForge")
st.sidebar.caption("Personal Skill Growth Tracker")
page = st.sidebar.radio(
    "Navigate",
    ["Dashboard", "My Skills", "Log Practice", "Practice History"],
)
st.sidebar.divider()
st.sidebar.caption("Tip: log your learning consistently to see your progress.")

# ---------- Dashboard ----------
if page == "Dashboard":
    st.subheader("Your learning dashboard")
    skills_df = load_skills()
    logs_df = load_logs()

    total_skills = len(skills_df)
    total_hours = float(logs_df["hours"].sum()) if not logs_df.empty else 0
    average_progress = float(skills_df["progress"].mean()) if not skills_df.empty else 0
    completed_skills = int((skills_df["progress"] >= 100).sum()) if not skills_df.empty else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Skills tracked", total_skills)
    c2.metric("Practice hours", f"{total_hours:.1f}")
    c3.metric("Average progress", f"{average_progress:.0f}%")
    c4.metric("Skills completed", completed_skills)

    left, right = st.columns([1.2, 1])
    with left:
        st.markdown("### Skill progress")
        if not skills_df.empty:
            chart_df = skills_df[["name", "progress", "category"]].copy()
            fig = px.bar(
                chart_df, x="progress", y="name", color="category",
                orientation="h", range_x=[0, 100],
                labels={"progress": "Progress (%)", "name": "Skill", "category": "Category"},
                title="Progress by skill",
            )
            fig.update_layout(height=max(300, 65 * len(chart_df)), yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("You haven't added any skills yet. Open **My Skills** to add your first goal.")

    with right:
        st.markdown("### Practice time by skill")
        if not logs_df.empty:
            hours_df = logs_df.groupby("skill", as_index=False)["hours"].sum()
            fig = px.pie(hours_df, names="skill", values="hours", hole=0.55,
                         title="Where your time goes")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Your practice chart will appear after you record a session.")

    st.markdown("### Your skills")
    if not skills_df.empty:
        display_df = skills_df[["name", "category", "target_hours", "progress"]].copy()
        display_df.columns = ["Skill", "Category", "Target hours", "Progress (%)"]
        st.dataframe(display_df, use_container_width=True, hide_index=True)
    else:
        st.write("Start by adding a skill such as Python, SQL, Excel, or Power BI.")

# ---------- My Skills ----------
elif page == "My Skills":
    st.subheader("My Skills")
    st.write("Add a learning goal or update the progress of a skill you already track.")

    with st.expander("➕ Add a new skill", expanded=load_skills().empty):
        with st.form("add_skill_form", clear_on_submit=True):
            name = st.text_input("Skill name", placeholder="e.g. Python")
            category = st.selectbox(
                "Category",
                ["Programming", "Data Analytics", "Communication", "Design", "Business", "Other"],
            )
            target_hours = st.number_input("Target learning hours", min_value=1.0, max_value=5000.0,
                                           value=20.0, step=1.0)
            submitted = st.form_submit_button("Add skill", type="primary")
            if submitted:
                if not name.strip():
                    st.error("Please enter a skill name.")
                else:
                    try:
                        with get_connection() as conn:
                            conn.execute(
                                "INSERT INTO skills (name, category, target_hours, progress, created_at) VALUES (?, ?, ?, 0, ?)",
                                (name.strip(), category, target_hours, date.today().isoformat()),
                            )
                        st.success(f"Added {name.strip()}!")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("That skill already exists. Choose a different name.")

    skills_df = load_skills()
    if skills_df.empty:
        st.info("No skills yet. Add your first skill above.")
    else:
        st.markdown("### Update progress")
        skill_names = skills_df["name"].tolist()
        selected_name = st.selectbox("Choose a skill", skill_names, key="progress_skill")
        selected_skill = skills_df[skills_df["name"] == selected_name].iloc[0]
        with st.form("update_progress_form"):
            new_progress = st.slider("Completion percentage", 0, 100,
                                     int(selected_skill["progress"]), 5)
            update_clicked = st.form_submit_button("Save progress", type="primary")
            if update_clicked:
                with get_connection() as conn:
                    conn.execute("UPDATE skills SET progress = ? WHERE id = ?",
                                 (new_progress, int(selected_skill["id"])))
                st.success("Progress updated.")
                st.rerun()

        st.markdown("### All skills")
        for _, skill in skills_df.iterrows():
            col1, col2, col3 = st.columns([3, 2, 1])
            col1.markdown(f"**{skill['name']}**  \n`{skill['category']}`")
            col2.progress(int(skill["progress"]) / 100, text=f"{int(skill['progress'])}% complete")
            col3.caption(f"Goal: {skill['target_hours']:g} hrs")

        with st.expander("🗑️ Delete a skill"):
            delete_name = st.selectbox("Select skill to delete", skill_names, key="delete_skill")
            confirm_delete = st.checkbox(f"I want to delete {delete_name} and its practice history.")
            if st.button("Delete selected skill", disabled=not confirm_delete):
                skill_id = int(skills_df.loc[skills_df["name"] == delete_name, "id"].iloc[0])
                with get_connection() as conn:
                    conn.execute("DELETE FROM practice_logs WHERE skill_id = ?", (skill_id,))
                    conn.execute("DELETE FROM skills WHERE id = ?", (skill_id,))
                st.success(f"Deleted {delete_name}.")
                st.rerun()

# ---------- Log Practice ----------
elif page == "Log Practice":
    st.subheader("Log a practice session")
    skills_df = load_skills()
    if skills_df.empty:
        st.warning("Add a skill first in **My Skills**, then come back here to record practice.")
    else:
        with st.form("practice_log_form", clear_on_submit=True):
            skill_choice = st.selectbox("Skill practiced", skills_df["name"].tolist())
            practice_date = st.date_input("Practice date", value=date.today(), max_value=date.today())
            hours = st.number_input("Time spent (hours)", min_value=0.25, max_value=24.0,
                                    value=1.0, step=0.25)
            notes = st.text_area("What did you learn?", placeholder="e.g. Practiced Python loops and functions")
            submitted = st.form_submit_button("Save practice session", type="primary")
            if submitted:
                skill_id = int(skills_df.loc[skills_df["name"] == skill_choice, "id"].iloc[0])
                with get_connection() as conn:
                    conn.execute(
                        "INSERT INTO practice_logs (skill_id, practice_date, hours, notes) VALUES (?, ?, ?, ?)",
                        (skill_id, practice_date.isoformat(), hours, notes.strip()),
                    )
                st.success("Practice session saved!")
                st.rerun()

# ---------- Practice History ----------
elif page == "Practice History":
    st.subheader("Practice history")
    logs_df = load_logs()
    if logs_df.empty:
        st.info("No practice sessions yet. Use **Log Practice** to add your first session.")
    else:
        total_hours = float(logs_df["hours"].sum())
        st.metric("Total recorded practice", f"{total_hours:.1f} hours")
        chart_df = logs_df.copy()
        chart_df["practice_date"] = pd.to_datetime(chart_df["practice_date"])
        daily_df = chart_df.groupby("practice_date", as_index=False)["hours"].sum()
        fig = px.line(daily_df, x="practice_date", y="hours", markers=True,
                      title="Practice hours over time",
                      labels={"practice_date": "Date", "hours": "Hours"})
        st.plotly_chart(fig, use_container_width=True)

        display_df = logs_df[["practice_date", "skill", "hours", "notes"]].copy()
        display_df.columns = ["Date", "Skill", "Hours", "Notes"]
        st.dataframe(display_df, use_container_width=True, hide_index=True)

        csv_data = logs_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download practice history as CSV",
            data=csv_data,
            file_name="skillforge_practice_history.csv",
            mime="text/csv",
        )

st.divider()
st.caption("SkillForge • Personal Skill Growth Tracker • Built with Python, Streamlit, SQLite, Pandas and Plotly")
