"""
Streamlit Web UI for the Bat Mitzvah Photography Leads Agent.

Pages:
  1. Dashboard   — table of all leads, filters, export
  2. Run Agent   — trigger a new search run with live log streaming
  3. Analytics   — charts: leads by city, platform, score distribution

Run:
    streamlit run app.py
"""

import asyncio
import sys
import threading
from pathlib import Path

import pandas as pd
import streamlit as st

# Allow running from project root without installing package
sys.path.insert(0, str(Path(__file__).parent / "src"))

from batmitzvah_leads.config import settings
from batmitzvah_leads.exporters.csv_exporter import export_csv
from batmitzvah_leads.exporters.json_exporter import export_json
from batmitzvah_leads.memory.lead_store import LeadStore

# ────────────────────────────────────────────────────────────────────────────
# Page config
# ────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="מוצא לידים | בת מצווה",
    page_icon="📸",
    layout="wide",
    initial_sidebar_state="expanded",
)

# RTL + Hebrew font style
st.markdown("""
<style>
    html, body, [class*="css"] { direction: rtl; }
    .stDataFrame { direction: ltr; }
    h1, h2, h3, .stMarkdown p { text-align: right; }
    .metric-label { font-size: 0.85rem; }
    .stButton button { width: 100%; }
    .lead-snippet {
        background: #f8f9fa;
        border-right: 3px solid #0068c9;
        padding: 8px 12px;
        border-radius: 4px;
        font-size: 0.9rem;
        color: #333;
        direction: rtl;
    }
</style>
""", unsafe_allow_html=True)

# ────────────────────────────────────────────────────────────────────────────
# Navigation — selectbox at top (always visible on mobile) + sidebar mirror
# ────────────────────────────────────────────────────────────────────────────
_PAGES = ["📋 דאשבורד לידים", "🚀 הרצת סוכן", "📊 אנליטיקה"]

store = LeadStore()

# Top navigation bar (visible even when sidebar is collapsed on mobile)
page = st.selectbox(
    "עמוד",
    options=_PAGES,
    label_visibility="collapsed",
    key="top_nav",
)

with st.sidebar:
    st.title("📸 לידים בת מצווה")
    st.markdown("---")
    sidebar_page = st.radio(
        "ניווט",
        options=_PAGES,
        index=_PAGES.index(page),
        label_visibility="collapsed",
        key="sidebar_nav",
    )
    # Keep sidebar and top nav in sync
    if sidebar_page != page:
        st.session_state["top_nav"] = sidebar_page
        st.rerun()

    st.markdown("---")
    total = store.count()
    st.metric("סה״כ לידים בDB", total)
    st.caption(f"DB: `{settings.leads_db_path}`")

    st.markdown("---")
    if st.button("🗑️ נקה נתונים", help="מוחק את כל הלידים — להשוואת ריצות"):
        Path(settings.leads_db_path).unlink(missing_ok=True)
        load_leads_df.clear()
        st.success("הנתונים נמחקו.")
        st.rerun()

# ────────────────────────────────────────────────────────────────────────────
# Helper: load leads as DataFrame
# ────────────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=30)
def load_leads_df(min_score: float = 0.0) -> pd.DataFrame:
    leads = store.get_all(min_score=min_score)
    if not leads:
        return pd.DataFrame()
    rows = []
    for l in leads:
        rows.append({
            "id": l.id,
            "שם": l.name or "–",
            "טלפון": l.phone_normalized or l.phone or "–",
            "אימייל": l.email or "–",
            "עיר": l.event_location or "–",
            "תאריך אירוע": l.event_date or "–",
            "ניקוד": round(l.score, 1),
            "ביטחון": round(l.confidence, 2),
            "פלטפורמה": l.source_platform,
            "קישור מקור": l.source_url,
            "ציטוט": (l.raw_snippet or "")[:120],
            "תאריך גילוי": l.discovered_at.strftime("%d/%m/%Y %H:%M") if l.discovered_at else "–",
            "run_id": l.run_id,
        })
    return pd.DataFrame(rows)


# ════════════════════════════════════════════════════════════════════════════
# PAGE 1 — Dashboard
# ════════════════════════════════════════════════════════════════════════════
if page == "📋 דאשבורד לידים":
    st.title("📋 דאשבורד לידים — בת מצווה")

    # ── Filters — 2 rows × 2 cols (mobile friendly) ──────────────────────────
    f1, f2 = st.columns(2)
    with f1:
        min_score = st.slider("ניקוד מינימלי", 0, 100, 30, step=5)
    with f2:
        platform_options = ["הכל", "ynet", "walla", "facebook", "instagram",
                            "baby-center", "tapuz", "mako", "momsisrael", "other"]
        platform_filter = st.selectbox("פלטפורמה", platform_options)
    f3, f4 = st.columns(2)
    with f3:
        city_input = st.text_input("חיפוש עיר", placeholder="תל אביב...")
    with f4:
        has_phone = st.checkbox("טלפון בלבד", value=False)

    df = load_leads_df(min_score=0)

    if df.empty:
        st.info("אין לידים ב-DB עדיין. הרץ את הסוכן מהעמוד 'הרצת סוכן'.")
        st.stop()

    # Apply filters
    mask = df["ניקוד"] >= min_score
    if platform_filter != "הכל":
        mask &= df["פלטפורמה"] == platform_filter
    if city_input:
        mask &= df["עיר"].str.contains(city_input, case=False, na=False)
    if has_phone:
        mask &= df["טלפון"] != "–"
    filtered = df[mask].copy()

    # ── KPI metrics ──────────────────────────────────────────────────────────
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("לידים מסוננים", len(filtered))
    m2.metric("עם טלפון", (filtered["טלפון"] != "–").sum())
    m3.metric("ניקוד ממוצע", f"{filtered['ניקוד'].mean():.1f}" if len(filtered) else "–")
    m4.metric("ערים שונות", filtered["עיר"].nunique())
    st.markdown("---")

    # ── Lead table ────────────────────────────────────────────────────────────
    display_cols = ["שם", "טלפון", "אימייל", "עיר", "תאריך אירוע",
                    "ניקוד", "פלטפורמה", "תאריך גילוי"]

    st.dataframe(
        filtered[display_cols].reset_index(drop=True),
        use_container_width=True,
        height=420,
        column_config={
            "ניקוד": st.column_config.ProgressColumn(
                "ניקוד", min_value=0, max_value=100, format="%d"
            ),
            "טלפון": st.column_config.TextColumn("טלפון", width="medium"),
        },
    )

    # ── Lead detail expander ──────────────────────────────────────────────────
    st.markdown("#### פרטי ליד")
    if not filtered.empty:
        selected_name = st.selectbox(
            "בחר ליד לפרטים",
            options=filtered["שם"].tolist(),
            label_visibility="collapsed",
        )
        row = filtered[filtered["שם"] == selected_name].iloc[0]
        dc1, dc2 = st.columns(2)
        with dc1:
            st.write(f"**שם:** {row['שם']}")
            st.write(f"**טלפון:** {row['טלפון']}")
            st.write(f"**אימייל:** {row['אימייל']}")
            st.write(f"**עיר:** {row['עיר']}")
        with dc2:
            st.write(f"**תאריך אירוע:** {row['תאריך אירוע']}")
            st.write(f"**ניקוד:** {row['ניקוד']}")
            st.write(f"**פלטפורמה:** {row['פלטפורמה']}")
            if row["קישור מקור"] != "–":
                st.write(f"**מקור:** [{row['קישור מקור'][:60]}...]({row['קישור מקור']})")
        if row["ציטוט"]:
            st.markdown(
                f'<div class="lead-snippet">{row["ציטוט"]}</div>',
                unsafe_allow_html=True,
            )

    # ── Export buttons ────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("#### ייצוא")
    ex1, ex2 = st.columns(2)

    with ex1:
        import io, csv as _csv
        buf = io.StringIO()
        # write CSV to buffer
        leads_for_export = store.get_all(min_score=min_score)
        if platform_filter != "הכל":
            leads_for_export = [l for l in leads_for_export if l.source_platform == platform_filter]
        if city_input:
            leads_for_export = [l for l in leads_for_export
                                 if city_input.lower() in (l.event_location or "").lower()]
        if has_phone:
            leads_for_export = [l for l in leads_for_export if l.phone_normalized or l.phone]

        import tempfile, os
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", encoding="utf-8-sig") as tmp:
            tmp_path = tmp.name
        export_csv(leads_for_export, tmp_path)
        csv_bytes = Path(tmp_path).read_bytes()
        os.unlink(tmp_path)

        st.download_button(
            label=f"⬇ הורד CSV ({len(leads_for_export)} לידים)",
            data=csv_bytes,
            file_name="leads_batmitzvah.csv",
            mime="text/csv",
            use_container_width=True,
        )

    with ex2:
        import json as _json
        import tempfile, os
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w", encoding="utf-8") as tmp:
            tmp_path = tmp.name
        export_json(leads_for_export, tmp_path)
        json_bytes = Path(tmp_path).read_bytes()
        os.unlink(tmp_path)

        st.download_button(
            label=f"⬇ הורד JSON ({len(leads_for_export)} לידים)",
            data=json_bytes,
            file_name="leads_batmitzvah.json",
            mime="application/json",
            use_container_width=True,
        )


# ════════════════════════════════════════════════════════════════════════════
# PAGE 2 — Run Agent
# ════════════════════════════════════════════════════════════════════════════
elif page == "🚀 הרצת סוכן":
    st.title("🚀 הרצת סוכן חיפוש לידים")

    # ── Run configuration — single column (mobile friendly) ─────────────────
    with st.form("run_config"):
        st.subheader("הגדרות ריצה")
        target = st.number_input("יעד לידים", min_value=5, max_value=200, value=50, step=5)
        location = st.text_input("פילטר עיר (אופציונלי)", placeholder="תל אביב")
        max_iter = st.number_input("מקסימום איטרציות", min_value=1, max_value=5, value=3)
        submitted = st.form_submit_button("▶ הפעל סוכן", type="primary", use_container_width=True)

    # ── Live log area ────────────────────────────────────────────────────────
    log_area = st.empty()
    status_area = st.empty()

    if submitted:
        # Check API keys
        if not settings.anthropic_api_key or not settings.tavily_api_key:
            st.error("חסרים API keys! הגדר ANTHROPIC_API_KEY ו-TAVILY_API_KEY ב-.env")
            st.stop()

        log_lines: list[str] = []

        def append_log(msg: str):
            log_lines.append(msg)
            log_area.code("\n".join(log_lines[-40:]), language=None)  # last 40 lines

        append_log("מפעיל סוכן...")
        append_log(f"יעד: {target} לידים | עיר: {location or 'כל ישראל'} | איטרציות: {max_iter}")
        append_log("─" * 60)

        result_container: dict = {}

        async def run_agent():
            import logging

            class UIHandler(logging.Handler):
                def emit(self, record):
                    append_log(f"[{record.levelname}] {record.getMessage()}")

            # Attach live log handler
            root_logger = logging.getLogger("batmitzvah_leads")
            root_logger.setLevel(logging.INFO)
            ui_handler = UIHandler()
            root_logger.addHandler(ui_handler)

            try:
                from batmitzvah_leads.pipeline.runner import LeadFinderPipeline
                settings.ensure_data_dirs()

                pipeline = LeadFinderPipeline(
                    target_leads=int(target),
                    location_filter=location,
                    max_iterations=int(max_iter),
                )
                result = await pipeline.run()
                result_container.update(result)
                result_container["pipeline"] = pipeline
            finally:
                root_logger.removeHandler(ui_handler)

        with st.spinner("הסוכן רץ..."):
            asyncio.run(run_agent())

        run_id = result_container.get("run_id", "")
        persisted = result_container.get("persisted_count", 0)

        append_log("─" * 60)
        append_log(f"✅ ריצה הסתיימה! נשמרו {persisted} לידים חדשים.")
        status_area.success(f"הסתיים! נמצאו **{persisted}** לידים חדשים (run: `{run_id[:8]}`)")

        # Invalidate cache so dashboard shows new leads
        load_leads_df.clear()

        # Quick export from run
        if persisted > 0:
            pipeline = result_container.get("pipeline")
            if pipeline:
                st.markdown("**הורד תוצאות הריצה:**")
                dl1, dl2 = st.columns(2)
                import tempfile, os
                with dl1:
                    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp:
                        tmp_path = tmp.name
                    pipeline.export_csv(tmp_path)
                    csv_bytes = Path(tmp_path).read_bytes()
                    os.unlink(tmp_path)
                    st.download_button(
                        "⬇ CSV לידים חדשים",
                        data=csv_bytes,
                        file_name=f"leads_{run_id[:8]}.csv",
                        mime="text/csv",
                        use_container_width=True,
                    )
                with dl2:
                    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
                        tmp_path = tmp.name
                    pipeline.export_json(tmp_path)
                    json_bytes = Path(tmp_path).read_bytes()
                    os.unlink(tmp_path)
                    st.download_button(
                        "⬇ JSON לידים חדשים",
                        data=json_bytes,
                        file_name=f"leads_{run_id[:8]}.json",
                        mime="application/json",
                        use_container_width=True,
                    )


# ════════════════════════════════════════════════════════════════════════════
# PAGE 3 — Analytics
# ════════════════════════════════════════════════════════════════════════════
elif page == "📊 אנליטיקה":
    st.title("📊 אנליטיקה")

    df = load_leads_df()
    if df.empty:
        st.info("אין נתונים עדיין.")
        st.stop()

    # ── Row 1: score distribution + platform pie ──────────────────────────────
    c1, c2 = st.columns(2)

    with c1:
        st.subheader("פיזור ניקוד לידים")
        st.bar_chart(df["ניקוד"].value_counts().sort_index())

    with c2:
        st.subheader("לידים לפי פלטפורמה")
        plat_counts = df["פלטפורמה"].value_counts()
        st.bar_chart(plat_counts)

    # ── Row 2: city breakdown + discovery over time ───────────────────────────
    c3, c4 = st.columns(2)

    with c3:
        st.subheader("Top 10 ערים")
        city_df = df[df["עיר"] != "–"]["עיר"].value_counts().head(10)
        st.bar_chart(city_df)

    with c4:
        st.subheader("גילוי לידים לאורך זמן")
        df["תאריך"] = pd.to_datetime(df["תאריך גילוי"], format="%d/%m/%Y %H:%M", errors="coerce")
        daily = df.dropna(subset=["תאריך"]).set_index("תאריך").resample("D").size()
        if not daily.empty:
            st.line_chart(daily)
        else:
            st.caption("אין מספיק נתונים")

    # ── Row 3: contact quality breakdown ─────────────────────────────────────
    st.subheader("איכות פרטי קשר")
    q1, q2, q3 = st.columns(3)
    has_phone_pct = (df["טלפון"] != "–").mean() * 100
    has_email_pct = (df["אימייל"] != "–").mean() * 100
    has_neither = 100 - max(has_phone_pct, has_email_pct)

    q1.metric("עם טלפון", f"{has_phone_pct:.1f}%")
    q2.metric("עם אימייל", f"{has_email_pct:.1f}%")
    q3.metric("ללא קשר", f"{has_neither:.1f}%")

    # ── Confidence scatter ────────────────────────────────────────────────────
    st.subheader("ניקוד vs. ביטחון LLM")
    scatter_df = df[["ניקוד", "ביטחון", "פלטפורמה"]].rename(
        columns={"ניקוד": "score", "ביטחון": "confidence"}
    )
    st.scatter_chart(scatter_df, x="confidence", y="score", color="פלטפורמה")
