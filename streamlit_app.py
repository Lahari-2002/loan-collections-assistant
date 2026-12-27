
import streamlit as st
import requests
import os

API = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="Loan Collections Assistant",
    page_icon="🏦"
)

st.title("🏦 Loan Collections Assistant")
st.caption("Synthetic data · Read-only assistant")

if "token" not in st.session_state:
    st.session_state.token = None

if "history" not in st.session_state:
    st.session_state.history = []

# LOGIN
if not st.session_state.token:
    with st.form("login"):
        st.subheader("Sign in")
        uid = st.text_input("User ID")
        pwd = st.text_input("Password", type="password")
        go = st.form_submit_button("Sign in")

    if go:
        try:
            r = requests.post(
                API + "/auth/login",
                json={"user_id": uid, "password": pwd},
                timeout=10
            )

            if r.ok:
                st.session_state.token = r.json()["access_token"]
                st.session_state.user = r.json()["user"]
                st.rerun()
            else:
                st.error("Sign-in failed. Check credentials.")

        except requests.RequestException:
            st.error("Authentication service unavailable. Try again.")

    st.info("Demo credentials are in README.md.")
    st.stop()

# USER DETAILS
u = st.session_state.user

with st.sidebar:
    st.write("**User:** " + u["user_id"])
    st.write("**Role:** " + u["role"])
    st.write("**Branch:** " + str(u.get("branch_id") or "All branches"))

    if st.button("Sign out"):
        try:
            requests.post(
                API + "/auth/logout",
                headers={
                    "Authorization": "Bearer " + st.session_state.token
                },
                timeout=5
            )
        except requests.RequestException:
            pass

        st.session_state.token = None
        st.session_state.history = []
        st.rerun()

# DISPLAY COMPLETE CONVERSATION
for item in st.session_state.history:
    with st.chat_message(item["role"]):
        st.markdown(item["content"])

# CHAT INPUT
q = st.chat_input("Ask about collections, loans or payments...")

if q:
    st.session_state.history.append({
        "role": "user",
        "content": q
    })

    with st.chat_message("user"):
        st.markdown(q)

    # SEND ONLY THE LATEST 8 HISTORY MESSAGES
    request_history = st.session_state.history[:-1][-8:]

    try:
        r = requests.post(
            API + "/chat",
            headers={
                "Authorization": "Bearer " + st.session_state.token
            },
            json={
                "question": q,
                "history": request_history
            },
            timeout=60
        )

        if r.status_code == 401:
            st.session_state.token = None
            st.warning("Session expired. Sign in again.")
            st.rerun()

        if r.status_code == 422:
            st.error("Request validation failed. Please check the chat request.")
            st.json(r.json())
            st.stop()

        r.raise_for_status()

        d = r.json()
        reply = d["answer"]

        with st.chat_message("assistant"):
            st.markdown(reply)

            with st.expander("Observability"):
                st.write("Mode:", d["mode"])
                st.json(d["metrics"])

    except requests.Timeout:
        reply = "The assistant took too long to respond. Please try again."

    except requests.RequestException:
        reply = "Service temporarily unavailable. Please try again. No data was changed."

    st.session_state.history.append({
        "role": "assistant",
        "content": reply
    })
