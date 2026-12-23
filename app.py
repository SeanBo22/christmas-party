from datetime import date, datetime
from zoneinfo import ZoneInfo
from pathlib import Path

import pandas as pd
import streamlit as st

# ---- Party details (edit these) ----
TITLE = "Christmas party"
PARTY_DATE = date(2027, 1, 9)
TIMEZONE = ZoneInfo("America/Denver")  # Mountain time, so the countdown flips at local midnight
DATE_LONG = "Saturday, January 9"
TIME = "6:30 PM"
WORKSHEET = "christmas"  # tab name in the Google Sheet

CSV_PATH = Path(__file__).parent / "christmas_signups.csv"
COLUMNS = ["name", "rsvp", "bringing", "white_elephant"]
RSVP_OPTIONS = ["Attending", "Maybe", "Can't make it"]
SNOW_FOR = {"Attending", "Maybe"}  # snow falls only for these answers
WHITE_ELEPHANT_OPTIONS = ["Yes", "No"]

st.set_page_config(page_title="Christmas party RSVP", page_icon="🎄", layout="centered")


# ---- Data ----
def use_gsheets():
    """Use Google Sheets when credentials are configured; otherwise fall back to a local CSV."""
    try:
        return "gsheets" in st.secrets.get("connections", {})
    except Exception:
        return False


def clean(df):
    df = df.copy()
    for col in COLUMNS:
        if col not in df.columns:
            df[col] = ""
    df = df[COLUMNS].dropna(how="all")
    return df.astype(object).fillna("").astype(str).reset_index(drop=True)


def read_fresh():
    """Read the latest RSVPs straight from the source (no cache)."""
    if use_gsheets():
        from streamlit_gsheets import GSheetsConnection

        return clean(st.connection("gsheets", type=GSheetsConnection).read(worksheet=WORKSHEET, ttl=0))
    if CSV_PATH.exists():
        try:
            return clean(pd.read_csv(CSV_PATH))
        except pd.errors.EmptyDataError:
            pass
    return pd.DataFrame(columns=COLUMNS)


@st.cache_data(ttl="30s", show_spinner="Checking the guest list...")
def load_data():
    """Cached guest list so page loads don't hit Google Sheets every time."""
    return read_fresh()


def save_data(df):
    df = clean(df)
    if use_gsheets():
        from streamlit_gsheets import GSheetsConnection

        st.connection("gsheets", type=GSheetsConnection).update(worksheet=WORKSHEET, data=df)
    else:
        df.to_csv(CSV_PATH, index=False)
    load_data.clear()


def upsert(name, rsvp, bringing, white_elephant, original_name=None):
    """Add or update one guest, re-reading first so we don't overwrite someone else's RSVP."""
    name, bringing = name[:60], bringing[:150]  # quiet length limits (no on-screen counter)
    df = read_fresh()
    match_name = (original_name or name).lower()
    row = [name, rsvp, bringing, white_elephant]
    matches = df.index[df["name"].str.lower() == match_name]
    if len(matches):
        df.loc[matches[0], COLUMNS] = row
        updated = True
    else:
        df = pd.concat([df, pd.DataFrame([dict(zip(COLUMNS, row))])], ignore_index=True)
        updated = False
    save_data(df)
    return updated


def remove(name):
    df = read_fresh()
    save_data(df[df["name"].str.lower() != name.lower()])


# Pressing Enter in the name or bringing box just leaves the box (the forms only submit by button).
# Streamlit has no setting for this, so a tiny fixed script handles it.
st.html(
    """<script>
    if (!window.__enterLeavesBox) {
      window.__enterLeavesBox = true;
      document.addEventListener("keydown", (e) => {
        const box = e.target.closest?.(
          '.st-key-rsvp_name, .st-key-rsvp_bringing, [class*="st-key-en_"], [class*="st-key-eb_"]'
        );
        if (e.key === "Enter" && box && e.target.tagName === "INPUT") e.target.blur();
      }, true);
    }
    </script>""",
    unsafe_allow_javascript=True,
)

# ---- Header ----
days_left = (PARTY_DATE - datetime.now(TIMEZONE).date()).days
if days_left > 1:
    countdown = f"{days_left} days to go"
elif days_left == 1:
    countdown = "Tomorrow!"
elif days_left == 0:
    countdown = "It's party day!"
else:
    countdown = "Thanks for coming!"

st.title(f"{TITLE} 🎄", text_alignment="center")
# Date and time are separate pieces so on narrow phones the time wraps as a unit (icon included).
with st.container(horizontal=True, horizontal_alignment="center", gap="small"):
    st.markdown(f"#### :red[:material/event: {DATE_LONG}]", width="content")
    st.markdown(f"#### :green[:material/schedule: {TIME}]", width="content")
with st.container(horizontal=True, horizontal_alignment="center"):
    st.badge(countdown, icon=":material/ac_unit:", color="red")

with st.card("White elephant: from-home edition", icon=":material/redeem:"):
    st.markdown(
        "No shopping! Wrap something you already own: a regift, a hidden gem, "
        "or something hilariously weird from the back of your closet."
    )

# ---- RSVP form ----
st.subheader("RSVP", icon=":material/mail:")

with st.form("rsvp_form", clear_on_submit=True, enter_to_submit=False):
    name = st.text_input(
        "Your name", placeholder="Jane Doe", required=True, key="rsvp_name"
    )
    rsvp = st.segmented_control(
        "Are you coming?", RSVP_OPTIONS, default="Attending", required=True, key="rsvp_status"
    )
    bringing = st.text_input(
        "What are you bringing?",
        placeholder="e.g. cookies, eggnog, chips & dip",
        key="rsvp_bringing",
    )
    white_elephant = st.segmented_control(
        "Joining the white elephant?",
        WHITE_ELEPHANT_OPTIONS,
        default="Yes",
        required=True,
        key="rsvp_white_elephant",
    )
    submit = st.form_submit_button("Save my RSVP", type="primary", icon=":material/celebration:")

if submit:
    cleaned_name = (name or "").strip()
    if not cleaned_name or not rsvp or not white_elephant:
        st.warning("Please fill in your name and pick an answer for each question.")
    else:
        updated = upsert(cleaned_name, rsvp, (bringing or "").strip(), white_elephant)
        if rsvp in SNOW_FOR:
            st.snow()
        st.success(
            "We'll see you there! 🎁" if rsvp == "Attending" else "Thanks for letting us know.",
            title=f"{'Updated' if updated else 'Saved'}, {cleaned_name}!",
            icon=":material/check_circle:",
        )

# ---- Guest list ----
st.subheader("Who's coming", icon=":material/groups:")
if flash := st.session_state.pop("flash", None):
    st.success(flash, icon=":material/check_circle:")
if st.session_state.pop("snow", False):
    st.snow()
df = load_data()

if df.empty:
    st.caption("No one has RSVP'd yet. Be the first to join us!")
else:
    attending = int((df["rsvp"] == "Attending").sum())
    maybe = int((df["rsvp"] == "Maybe").sum())
    playing = int((df["white_elephant"] == "Yes").sum())

    with st.grid(3):
        st.metric("Attending", attending, border=True)
        st.metric("Maybe", maybe, border=True)
        st.metric("Mystery items", playing, border=True)

    st.dataframe(
        df,
        hide_index=True,
        alt=f"Guest list: {attending} attending, {maybe} maybe, {playing} in the white elephant",
        column_config={
            "name": st.column_config.TextColumn("Guest"),
            "rsvp": st.column_config.TextColumn("RSVP"),
            "bringing": st.column_config.TextColumn("Bringing"),
            "white_elephant": st.column_config.TextColumn("White elephant"),
        },
    )

    # ---- Edit / remove ----
    with st.expander("Update or remove your RSVP", icon=":material/edit:"):
        selected_name = st.selectbox("Choose your name", df["name"].tolist(), key="edit_pick")
        selected = df[df["name"] == selected_name].iloc[0]
        k = selected_name  # keys tied to the guest so fields refresh when the name changes

        with st.form("edit_rsvp", border=False, enter_to_submit=False):
            new_name = st.text_input(
                "Change your name (optional)",
                placeholder=selected_name,
                help="Only fill this in to fix a typo or change how your name shows. Leave blank to keep it.",
                key=f"en_{k}",
            )
            edit_rsvp = st.segmented_control(
                "Are you coming?",
                RSVP_OPTIONS,
                default=selected["rsvp"] if selected["rsvp"] in RSVP_OPTIONS else "Attending",
                required=True,
                key=f"er_{k}",
            )
            edit_bringing = st.text_input(
                "What are you bringing?", value=selected["bringing"], key=f"eb_{k}"
            )
            edit_white_elephant = st.segmented_control(
                "Joining the white elephant?",
                WHITE_ELEPHANT_OPTIONS,
                default=(
                    selected["white_elephant"]
                    if selected["white_elephant"] in WHITE_ELEPHANT_OPTIONS
                    else "Yes"
                ),
                required=True,
                key=f"ew_{k}",
            )
            with st.container(horizontal=True):
                update_button = st.form_submit_button("Update", type="primary", icon=":material/save:")
                remove_button = st.form_submit_button("Remove", icon=":material/delete:")

        if update_button:
            upsert(
                (new_name or "").strip() or selected_name,
                edit_rsvp,
                (edit_bringing or "").strip(),
                edit_white_elephant,
                original_name=selected_name,
            )
            st.session_state["flash"] = "Your RSVP has been updated."
            st.session_state["snow"] = edit_rsvp in SNOW_FOR
            st.rerun()

        if remove_button:
            remove(selected_name)
            st.session_state["flash"] = f"{selected_name} was removed from the guest list."
            st.rerun()
