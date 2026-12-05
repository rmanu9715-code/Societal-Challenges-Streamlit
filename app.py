import streamlit as st
from dotenv import load_dotenv
load_dotenv()
from database import init_db, authenticate, create_user, get_user_by_email, create_issue, list_issues, get_issue, add_comment, update_issue_status, get_dashboard_stats, get_comments, vote_issue, has_voted
from ai_helper import analyze_problem
from utils import export_issues_csv

st.set_page_config(page_title="CivicBridge | Societal Challenges", page_icon="🌍", layout="wide")
init_db()

st.markdown("""
<style>
.block-container {padding-top: 1.6rem; max-width: 1200px;}
.hero {padding: 1.6rem 1.8rem; border-radius: 18px; background: linear-gradient(120deg,#102a43,#176b87); color:white; margin-bottom:1rem;}
.hero h1 {color:white; margin:0;}
.hero p {color:#e6f4f7; margin:.35rem 0 0 0;}
.small-muted {color:#64748b; font-size:.9rem;}
div[data-testid="stMetric"] {border:1px solid #e5e7eb; padding:14px; border-radius:12px;}
</style>
""", unsafe_allow_html=True)

if "user" not in st.session_state:
    st.session_state.user = None

def login_screen():
    st.markdown('<div class="hero"><h1>🌍 CivicBridge</h1><p>Report local challenges. Collaborate on practical solutions.</p></div>', unsafe_allow_html=True)
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Sign in")
        with st.form("login_form"):
            email = st.text_input("Email", key="login_email")
            password = st.text_input("Password", type="password", key="login_password")
            submitted = st.form_submit_button("Sign in", use_container_width=True)
            if submitted:
                user = authenticate(email.strip().lower(), password)
                if user:
                    st.session_state.user = user
                    st.rerun()
                else:
                    st.error("Incorrect email or password.")
    with right:
        st.subheader("Create an account")
        with st.form("register_form"):
            name = st.text_input("Full name")
            reg_email = st.text_input("Email address")
            role = st.selectbox("I am a", ["Student", "University representative", "Industry representative"])
            org = st.text_input("University / organisation (optional)")
            pw = st.text_input("Create password", type="password")
            pw2 = st.text_input("Confirm password", type="password")
            submitted = st.form_submit_button("Create account", use_container_width=True)
            if submitted:
                if not name.strip() or not reg_email.strip() or not pw:
                    st.error("Please complete name, email and password.")
                elif pw != pw2:
                    st.error("Passwords do not match.")
                elif len(pw) < 8:
                    st.error("Use a password with at least 8 characters.")
                else:
                    ok, message = create_user(name.strip(), reg_email.strip().lower(), pw, role, org.strip())
                    if ok:
                        st.success("Account created. You can now sign in.")
                    else:
                        st.error(message)
    st.info("This is an academic prototype. Use a test password, not a password you use elsewhere.")

if not st.session_state.user:
    login_screen()
    st.stop()

user = st.session_state.user
with st.sidebar:
    st.title("🌍 CivicBridge")
    st.caption(f"Signed in as **{user['name']}**")
    st.caption(f"{user['role']} · {user.get('organisation') or 'No organisation'}")
    page = st.radio("Navigate", ["Overview", "Report a challenge", "Explore challenges", "Collaboration", "AI problem assistant", "Analytics", "Admin"])
    st.divider()
    if st.button("Sign out", use_container_width=True):
        st.session_state.user = None
        st.rerun()

st.markdown(f"## {page}")
if page == "Overview":
    st.markdown('<div class="hero"><h1>Small reports. Shared solutions.</h1><p>A collaboration space for students, universities and industry to work on societal challenges.</p></div>', unsafe_allow_html=True)
    stats = get_dashboard_stats()
    cols = st.columns(4)
    for col, label, val in zip(cols, ["Challenges reported", "Open challenges", "Solutions / comments", "Community members"], [stats["total"], stats["open"], stats["comments"], stats["users"]]):
        col.metric(label, val)
    st.subheader("Recently reported")
    recent = list_issues(limit=5)
    if recent:
        for issue in recent:
            with st.container(border=True):
                st.markdown(f"**{issue['title']}**  ·  `{issue['category']}` · `{issue['status']}`")
                st.write(issue["description"][:260] + ("…" if len(issue["description"]) > 260 else ""))
                st.caption(f"Reported by {issue['reporter']} · {issue['created_at']}")
    else:
        st.info("No challenges have been reported yet. Start by submitting one.")

elif page == "Report a challenge":
    st.write("Describe a real issue affecting a community. Avoid posting personal or confidential information.")
    with st.form("issue_form"):
        title = st.text_input("Challenge title")
        category = st.selectbox("Category", ["Education", "Healthcare", "Environment", "Transport", "Public safety", "Accessibility", "Water & sanitation", "Employment", "Other"])
        location = st.text_input("Location / community")
        urgency = st.select_slider("Urgency", options=["Low", "Medium", "High", "Critical"], value="Medium")
        description = st.text_area("Describe the problem", height=150)
        impact = st.text_area("Who is affected and what is the impact?", height=90)
        submit = st.form_submit_button("Submit challenge", type="primary")
        if submit:
            if len(title.strip()) < 5 or len(description.strip()) < 20:
                st.error("Enter a title (at least 5 characters) and description (at least 20 characters).")
            else:
                issue_id = create_issue(title.strip(), category, location.strip(), urgency, description.strip(), impact.strip(), user["id"])
                st.success(f"Challenge submitted successfully. Reference: CB-{issue_id:04d}")
                st.rerun()

elif page == "Explore challenges":
    all_issues = list_issues()
    c1, c2, c3 = st.columns(3)
    with c1: search = st.text_input("Search title, description or location")
    with c2: cat = st.selectbox("Category", ["All"] + ["Education", "Healthcare", "Environment", "Transport", "Public safety", "Accessibility", "Water & sanitation", "Employment", "Other"])
    with c3: status = st.selectbox("Status", ["All", "Open", "In progress", "Resolved", "Closed"])
    filtered = [x for x in all_issues if (cat == "All" or x["category"] == cat) and (status == "All" or x["status"] == status) and (search.lower() in (x["title"]+" "+x["description"]+" "+x["location"]).lower())]
    st.caption(f"{len(filtered)} challenge(s) found")
    if not filtered: st.info("No matching challenges.")
    for issue in filtered:
        with st.container(border=True):
            a, b = st.columns([5,1])
            with a:
                st.subheader(issue["title"])
                st.caption(f"CB-{issue['id']:04d} · {issue['category']} · {issue['location'] or 'Location not specified'} · {issue['status']}")
            with b: st.metric("Support", issue["votes"])
            st.write(issue["description"])
            if issue["impact"]: st.markdown(f"**Impact:** {issue['impact']}")
            st.caption(f"Urgency: {issue['urgency']} · Submitted by {issue['reporter']} · {issue['created_at']}")
            if not has_voted(issue["id"], user["id"]):
                if st.button("👍 Support this challenge", key=f"vote_{issue['id']}"):
                    vote_issue(issue["id"], user["id"])
                    st.rerun()
            else:
                st.caption("You have supported this challenge.")

elif page == "Collaboration":
    issues = list_issues()
    if not issues:
        st.info("Submit a challenge first to start collaboration.")
    else:
        options = {f"CB-{i['id']:04d} · {i['title']}": i["id"] for i in issues}
        selected = st.selectbox("Choose a challenge", list(options.keys()))
        issue = get_issue(options[selected])
        st.subheader(issue["title"])
        st.write(issue["description"])
        st.caption(f"{issue['category']} · {issue['status']} · {issue['location']}")
        st.markdown("### Discussion and proposed solutions")
        comments = get_comments(issue["id"])
        if comments:
            for c in comments:
                with st.container(border=True):
                    st.markdown(f"**{c['author']}** · {c['created_at']}")
                    st.write(c["body"])
        else: st.info("No contributions yet. Be the first to suggest a solution.")
        with st.form("comment_form"):
            body = st.text_area("Your idea, resource or proposed solution", height=120)
            send = st.form_submit_button("Post contribution")
            if send:
                if len(body.strip()) < 5: st.error("Please add a little more detail.")
                else:
                    add_comment(issue["id"], user["id"], body.strip())
                    st.success("Contribution posted.")
                    st.rerun()

elif page == "AI problem assistant":
    st.write("Get a suggested category, urgency level and practical next steps from a problem description.")
    problem = st.text_area("Paste a challenge description", height=180, placeholder="Example: Students in a rural area travel long distances to reach the nearest public library...")
    if st.button("Analyse challenge", type="primary"):
        if len(problem.strip()) < 20:
            st.warning("Please enter at least 20 characters.")
        else:
            with st.spinner("Analysing..."):
                result = analyze_problem(problem.strip())
            st.markdown("### AI-assisted analysis")
            st.info(result["summary"])
            x, y = st.columns(2)
            x.metric("Suggested category", result["category"])
            y.metric("Suggested urgency", result["urgency"])
            st.markdown("**Potential next steps**")
            for item in result["steps"]: st.markdown(f"- {item}")
            st.caption(result["source_note"])

elif page == "Analytics":
    stats = get_dashboard_stats()
    issues = list_issues()
    st.metric("Total challenges", stats["total"])
    if issues:
        import pandas as pd
        import plotly.express as px
        df = pd.DataFrame(issues)
        c1, c2 = st.columns(2)
        with c1:
            counts = df.groupby("category").size().reset_index(name="Challenges")
            st.plotly_chart(px.bar(counts, x="category", y="Challenges", title="Challenges by category"), use_container_width=True)
        with c2:
            counts = df.groupby("status").size().reset_index(name="Challenges")
            st.plotly_chart(px.pie(counts, names="status", values="Challenges", title="Challenge status"), use_container_width=True)
        st.download_button("⬇ Download challenges CSV (Power BI ready)", data=export_issues_csv(issues), file_name="civicbridge_challenges.csv", mime="text/csv")
        st.caption("Power BI: Get Data → Text/CSV → select the downloaded file.")
    else:
        st.info("Analytics will appear after challenges are submitted.")

elif page == "Admin":
    if user["role"] != "Admin":
        st.warning("Admin access only. Sign in with an account assigned the Admin role.")
    else:
        issues = list_issues()
        st.write("Review submissions and update their progress.")
        if not issues: st.info("No challenges to review.")
        for issue in issues:
            with st.container(border=True):
                st.markdown(f"**CB-{issue['id']:04d} · {issue['title']}**")
                st.caption(f"{issue['category']} · {issue['urgency']} urgency · {issue['reporter']}")
                new_status = st.selectbox("Status", ["Open", "In progress", "Resolved", "Closed"], index=["Open", "In progress", "Resolved", "Closed"].index(issue["status"]), key=f"status_{issue['id']}")
                if st.button("Save status", key=f"save_{issue['id']}"):
                    update_issue_status(issue["id"], new_status)
                    st.success("Status updated.")
                    st.rerun()
