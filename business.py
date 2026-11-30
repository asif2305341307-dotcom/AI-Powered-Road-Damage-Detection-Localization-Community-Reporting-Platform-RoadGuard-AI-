"""Business model page: who needs RoadGuard AI, how it could earn money, and a simple calculator.

All numbers in the calculator are ILLUSTRATIVE ASSUMPTIONS to be replaced with real market
research (interviews, quotes, price lists). Nothing here is a market statistic.
"""
import pandas as pd
import streamlit as st


def render():
    st.header("Business model")
    st.caption("How RoadGuard AI could be sold, and who needs it. Figures below are assumptions to validate, not facts.")

    st.subheader("Value proposition")
    st.markdown(
        "- **One place for road-damage reports:** photo, location, AI estimate, admin verification and status tracking.\n"
        "- **Less manual checking:** AI pre-classifies images; administrators only confirm or correct.\n"
        "- **Safer travel decisions:** route check shows reported damage along a route.\n"
        "- **Evidence for maintenance:** analytics by area, type and status, plus road-video inspection.")

    st.subheader("Who needs it (customers)")
    st.table(pd.DataFrame([
        ["City corporations and municipalities (for example Dhaka North and South City Corporation)",
         "Collect and prioritise citizen reports; see damage by ward; track repairs",
         "Subscription per ward or zone; set-up and training"],
        ["Roads and Highways Department, LGED",
         "Inspect long road stretches from vehicle video instead of walking surveys",
         "Per-kilometre video inspection service; reports"],
        ["Delivery, logistics and ride-hailing fleets",
         "Avoid damaged routes, reduce vehicle wear and delays",
         "Route-safety subscription for fleets"],
        ["Insurers and vehicle-maintenance companies",
         "Location-based risk data and claim evidence",
         "Data and analytics reports"],
        ["Road contractors",
         "Verified work lists and proof that a repair was done",
         "Per-project or per-seat licence"],
        ["Citizens, schools, universities, NGOs",
         "Report problems and check routes for free",
         "Free tier (this also builds the data)"],
    ], columns=["Customer", "Why they need it", "What they would pay for"]))

    st.subheader("Ways to earn")
    st.markdown(
        "1. **Subscription (SaaS) for authorities:** monthly price per ward or zone for the dashboard and analytics.\n"
        "2. **Inspection service:** price per kilometre of analysed road video.\n"
        "3. **Fleet subscription:** route-safety checks for logistics and ride-hailing teams.\n"
        "4. **Data and reports:** periodic area reports for insurers and planners (privacy-safe, aggregated).\n"
        "5. **Free citizen app:** keeps reports flowing; it is the data source for everything above.")

    st.subheader("Simple revenue calculator (illustrative)")
    c1, c2 = st.columns(2)
    with c1:
        orgs = st.slider("Paying authorities (zones or wards)", 0, 50, 5)
        org_price = st.number_input("Price per zone per month (BDT, assumption)", 0, 1_000_000, 30_000, 5_000)
        fleets = st.slider("Paying fleets", 0, 100, 5)
        fleet_price = st.number_input("Price per fleet per month (BDT, assumption)", 0, 1_000_000, 15_000, 5_000)
    with c2:
        km = st.slider("Road kilometres inspected per month", 0, 2000, 100)
        km_price = st.number_input("Price per kilometre inspected (BDT, assumption)", 0, 50_000, 500, 100)
        cost = st.number_input("Monthly running cost (cloud/GPU, maps, support; BDT, assumption)", 0, 5_000_000, 150_000, 10_000)
    revenue = orgs * org_price + fleets * fleet_price + km * km_price
    m = st.columns(3)
    m[0].metric("Monthly revenue", f"{revenue:,.0f} BDT")
    m[1].metric("Monthly cost", f"{cost:,.0f} BDT")
    m[2].metric("Monthly result", f"{revenue - cost:,.0f} BDT")
    if org_price:
        st.caption(f"Authorities-only break-even: about {-(-cost // org_price):,} zones at this price.")
    st.caption("Replace every assumption with numbers from real conversations with customers before presenting these as a plan.")

    st.subheader("How to start (go-to-market)")
    st.markdown(
        "1. **Pilot** on one campus or ward; count reports, verification time and repairs.\n"
        "2. **Prove value** with a short case study (before and after, with real numbers).\n"
        "3. **Approach** a city corporation zone office with the pilot results.\n"
        "4. **Add fleets** once route safety has enough verified data.\n"
        "5. **Expand** area by area.")

    st.subheader("Costs, risks and things to check")
    st.markdown(
        "- **Costs:** GPU time for training and inference, Google Maps API usage, storage, annotation of local data, support staff.\n"
        "- **Data:** RDD2022 contains no Bangladeshi roads; collect local images to improve accuracy.\n"
        "- **Licences:** check the dataset licence for commercial use, and note that Ultralytics YOLO is AGPL-3.0 "
        "unless you buy a commercial licence, which matters if the product is sold as closed software.\n"
        "- **Privacy:** minimise personal data; EXIF is removed on upload.\n"
        "- **Trust:** AI estimates stay separate from admin-verified results; no official repair decisions.\n"
        "- **Validate demand:** interview 5 to 10 real potential customers before choosing prices.")
