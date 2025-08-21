
import os
from datetime import datetime
from typing import List
import pandas as pd
import streamlit as st
from sqlalchemy.orm import Session
from db import SessionLocal, init_db, Listing
from ingestion import upsert_listing

st.set_page_config(page_title="Listing Reviewer", layout="wide")
init_db()

APP_PASSWORD = os.getenv("APP_PASSWORD")
if APP_PASSWORD:
    st.sidebar.header("Sign in")
    pw = st.sidebar.text_input("Team password", type="password")
    if pw != APP_PASSWORD:
        st.error("Enter the team password to continue.")
        st.stop()

st.title("Listing Reviewer")

st.sidebar.header("Ingest")
uploaded = st.sidebar.file_uploader("Upload CSV (listings)", type=["csv"])
if uploaded is not None:
    inserted=updated=skipped=0
    df = pd.read_csv(uploaded)
    with SessionLocal() as db:
        for _, row in df.iterrows():
            data = {k: (row[k] if k in row else None) for k in df.columns}
            res = upsert_listing(db, data)
            if res["action"] == "inserted": inserted+=1
            elif res["action"] == "updated": updated+=1
            else: skipped+=1
    st.sidebar.success(f"Imported {inserted} new, {updated} updated, {skipped} duplicates.")

with st.sidebar.expander("Add one manually"):
    with st.form("manual_add"):
        url = st.text_input("URL")
        address = st.text_input("Address")
        city = st.text_input("City")
        state = st.text_input("State")
        postal = st.text_input("ZIP")
        price = st.text_input("Price")
        beds = st.text_input("Beds")
        baths = st.text_input("Baths")
        submitted = st.form_submit_button("Add/Upsert")
        if submitted:
            data = {
                "url": url or None, "address": address or None, "city": city or None, "state": state or None,
                "postal_code": postal or None, "price": int(float(price)) if price else None,
                "beds": float(beds) if beds else None, "baths": float(baths) if baths else None,
                "source": "manual", "listed_at": datetime.utcnow(),
            }
            with SessionLocal() as db:
                res = upsert_listing(db, data)
            st.success(f"{res['action'].capitalize()} listing.")

st.sidebar.markdown("---")
hide_reviewed = st.sidebar.checkbox("Hide reviewed", value=True)
text_query = st.sidebar.text_input("Search address/city/notes")
category_filter = st.sidebar.text_input("Filter by category tag (contains)")

with SessionLocal() as db:
    q = db.query(Listing)
    if hide_reviewed: q = q.filter(Listing.reviewed == False)
    if text_query:
        like = f"%{text_query.lower()}%"
        q = q.filter((Listing.address.ilike(like)) | (Listing.city.ilike(like)) | (Listing.notes.ilike(like)))
    if category_filter:
        like2 = f"%{category_filter.lower()}%"
        q = q.filter(Listing.categories.ilike(like2))
    q = q.order_by(Listing.created_at.desc())
    results: List[Listing] = q.limit(500).all()

left, right = st.columns([2,3])

with left:
    st.subheader("Queue")
    if not results:
        st.info("No items match your filters.")
    else:
        df = pd.DataFrame([{
            "id": r.id, "source": r.source, "price": r.price, "address": r.address,
            "city": r.city, "state": r.state, "zip": r.postal_code,
            "status": r.status, "reviewed": r.reviewed, "categories": r.categories, "created_at": r.created_at
        } for r in results])
        st.dataframe(df, use_container_width=True, height=480)

with right:
    st.subheader("Detail / Review")
    if results:
        selected_id = st.selectbox("Select listing ID to review", [r.id for r in results])
        current = next((r for r in results if r.id == selected_id), None)
        if current:
            st.markdown(f"### {current.address or '(no address)'}")
            st.write(f"**URL:** {current.url or '-'}")
            st.write(f"**Price:** {current.price or '-'} | **Beds/Baths:** {current.beds or '-'} / {current.baths or '-'}")
            st.write(f"**City/State/ZIP:** {current.city or '-'}, {current.state or '-'} {current.postal_code or ''}")
            st.write(f"**Status:** {current.status or '-'}")
            st.write(f"**First Image:** {current.first_image_url or '-'}")
            st.write(f"**Notes:** {current.notes or ''}")
            st.write(f"**Categories:** {current.categories or ''}")
            with st.form("review_form"):
                reviewed = st.checkbox("Mark as reviewed", value=current.reviewed)
                categories = st.text_input("Categories (comma-separated)", value=current.categories or "")
                notes = st.text_area("Notes", value=current.notes or "", height=120)
                status = st.selectbox("Status", ["active","pending","sold","off_market"], index=["active","pending","sold","off_market"].index(current.status or "active"))
                submit = st.form_submit_button("Save")
                if submit:
                    with SessionLocal() as db2:
                        rec = db2.query(Listing).get(current.id)
                        rec.reviewed = reviewed
                        rec.reviewed_at = datetime.utcnow() if reviewed else None
                        rec.categories = categories
                        rec.notes = notes
                        rec.status = status
                        db2.add(rec); db2.commit()
                    st.success("Saved.")
