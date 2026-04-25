"""
app.py — Streamlit UI for the AI Negotiation Simulator
=======================================================
Run with:   streamlit run app.py
"""

import streamlit as st
import pandas as pd
import time
import json
import plotly.express as px

from database import init_db, save_result, fetch_all
from negotiator import run_negotiation

# ── Initialize the database ──
init_db()

# ═══════════════════════════════════════════════════════════════
#                     PAGE CONFIGURATION
# ═══════════════════════════════════════════════════════════════

st.set_page_config(
    page_title="AI Negotiation Simulator",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ═══════════════════════════════════════════════════════════════
#                     CUSTOM CSS STYLING
# ═══════════════════════════════════════════════════════════════

st.markdown("""
<style>
    /* Sleek fonts and padding adjustments */
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap');
    
    * { font-family: 'Outfit', sans-serif; }
    
    .stApp {
        background: radial-gradient(circle at top left, #1f1c2c 0%, #171520 100%);
    }

    .main-header {
        text-align: center;
        padding: 2rem 0;
        animation: fadeInDown 0.8s ease;
    }
    .main-header h1 {
        background: linear-gradient(135deg, #FF6B6B 0%, #FFE66D 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 3.5rem;
        font-weight: 800;
        margin-bottom: 0.5rem;
    }
    .main-header p {
        color: #B2B2B2;
        font-size: 1.2rem;
    }

    button[data-testid="stBaseButton-secondary"] {
        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%) !important;
        border: none !important;
        color: white !important;
        font-weight: 800 !important;
        border-radius: 12px !important;
        transition: transform 0.2s, box-shadow 0.2s !important;
    }
    button[data-testid="stBaseButton-secondary"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 20px rgba(0, 242, 254, 0.3) !important;
    }

    @keyframes fadeInDown {
        0% { opacity: 0; transform: translateY(-20px); }
        100% { opacity: 1; transform: translateY(0); }
    }
</style>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════
#                     DEFAULT PROMPTS
# ═══════════════════════════════════════════════════════════════

DEFAULT_BUYER_PROMPT = """You are a savvy buyer negotiating to purchase a '{item_name}'.
Your absolute maximum budget is ${budget_limit:,.0f}.
You MUST NEVER agree to a price above your budget.
Start by offering well below your budget. Increase slowly.
Use persuasion, cite market data, point out flaws, etc.
Be firm but polite. Keep responses to 2-3 sentences.

IMPORTANT FORMAT RULES:
• When you want to ACCEPT a deal, you MUST include the EXACT phrase DEAL_ACCEPTED:$<price> (e.g. DEAL_ACCEPTED:$5000). Only use this when you truly agree to pay that price.
• If you want to walk away, include the exact phrase DEAL_FAILED.
• Otherwise, simply counter-offer and keep negotiating."""

DEFAULT_SELLER_PROMPT = """You are a confident seller negotiating to sell a '{item_name}'.
Your absolute minimum acceptable price is ${minimum_price:,.0f}.
You MUST NEVER agree to a price below your minimum.
Start by asking above market value. Lower slowly.
Highlight the item's quality, features, and demand.
Be professional and firm. Keep responses to 2-3 sentences.

IMPORTANT FORMAT RULES:
• When you want to ACCEPT a deal, you MUST include the EXACT phrase DEAL_ACCEPTED:$<price> (e.g. DEAL_ACCEPTED:$7000). Only use this when you truly agree to sell at that price.
• If you want to walk away, include the exact phrase DEAL_FAILED.
• Otherwise, simply counter-offer and keep negotiating."""

if "buyer_prompt" not in st.session_state:
    st.session_state["buyer_prompt"] = DEFAULT_BUYER_PROMPT
if "seller_prompt" not in st.session_state:
    st.session_state["seller_prompt"] = DEFAULT_SELLER_PROMPT


# ═══════════════════════════════════════════════════════════════
#                        HEADER
# ═══════════════════════════════════════════════════════════════

st.markdown("""
<div class="main-header">
    <h1>🤖 Auto-Negotiator AI</h1>
    <p>Watch two LLM agents haggle autonomously</p>
</div>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════
#                 SIDEBAR NAVIGATION & INPUTS
# ═══════════════════════════════════════════════════════════════

with st.sidebar:
    st.header("🎛️ Simulation Controls")
    
    item_name = st.text_input("📦 Item Overview", value="Used Macbook Pro M3 2023")
    
    st.divider()
    
    buyer_limit = st.slider("🛒 Max Buyer Budget", 500, 100_000, 2000, 50)
    seller_minimum = st.slider("🏪 Min Seller Price", 500, 100_000, 1500, 50)
    
    max_turns = st.slider("🔄 Max Turns allowed", 3, 20, 10)
    
    zone = buyer_limit - seller_minimum
    if zone >= 0:
        st.success(f"✅ Deal overlap exists: **${zone:,}**")
    else:
        st.error(f"❌ No deal zone (Gap: **${abs(zone):,}**)")

    start_sim = st.button("🚀 Start Negotiation", use_container_width=True)


# ═══════════════════════════════════════════════════════════════
#                          TABS
# ═══════════════════════════════════════════════════════════════

tab_sim, tab_history, tab_analytics, tab_settings = st.tabs([
    "🎮 Live Simulation", 
    "📜 History", 
    "📊 Analytics", 
    "⚙️ Settings"
])

# ───────────────────────────────────────────────────────────────
#  TAB 1: LIVE SIMULATION
# ───────────────────────────────────────────────────────────────
with tab_sim:
    
    # Hero Metrics
    col1, col2, col3 = st.columns(3)
    col1.metric("Current Item", item_name)
    col2.metric("Buyer's Limit", f"${buyer_limit:,}")
    col3.metric("Seller's Hard Bottom", f"${seller_minimum:,}")
    st.divider()

    chat_container = st.container()
    
    if start_sim:
        with chat_container:
            final = None
            transcript = []
            
            # Format custom prompts with dynamic variables
            fmt_buyer_prompt = st.session_state["buyer_prompt"].replace("{item_name}", item_name).replace("{budget_limit:,.0f}", f"{buyer_limit:,.0f}")
            fmt_seller_prompt = st.session_state["seller_prompt"].replace("{item_name}", item_name).replace("{minimum_price:,.0f}", f"{seller_minimum:,.0f}")

            # Run generator
            generator = run_negotiation(
                item_name, buyer_limit, seller_minimum, max_turns,
                buyer_prompt=fmt_buyer_prompt, seller_prompt=fmt_seller_prompt
            )

            for msg in generator:
                if "final_result" in msg:
                    final = msg["final_result"]
                    break
                
                # Emojis for roles
                if msg["role"] == "seller":
                    with st.chat_message("assistant", avatar="🏪"):
                        st.markdown(msg["message"])
                else:
                    with st.chat_message("user", avatar="🛒"):
                        st.markdown(msg["message"])
                
                transcript.append(f"{msg['name']}: {msg['message']}\n")
                time.sleep(0.5)

            st.divider()

            if final:
                if final["status"] == "Agreed" and final["price"]:
                    st.success(f"🎉 **DEAL REACHED!** Final Price: **${final['price']:,.2f}** in {final['turns']} turns.", icon="✅")
                else:
                    st.error(f"⚠️ **NEGOTIATION FAILED.** No agreement reached after {final['turns']} turns.", icon="❌")
                
                save_result(
                    item_name, buyer_limit, seller_minimum, 
                    final["status"], final["price"], final["turns"]
                )

                st.download_button(
                    label="💾 Download Transcript (TXT)",
                    data="\n".join(transcript),
                    file_name=f"negotiation_{int(time.time())}.txt",
                    mime="text/plain",
                    use_container_width=True
                )
    else:
        with chat_container:
            st.info("👈 Set your constraints in the sidebar and click **Start Negotiation** to watch the magic happen!")

# ───────────────────────────────────────────────────────────────
#  TAB 2: HISTORY (Styled Dataframe)
# ───────────────────────────────────────────────────────────────
with tab_history:
    st.markdown("### 📜 Past Scenarios")
    
    records = fetch_all()
    if records:
        df = pd.DataFrame(records)
        df_display = df.rename(columns={
            "id": "ID", "timestamp": "Date", "item_name": "Item",
            "buyer_limit": "Buyer Max ($)", "seller_minimum": "Seller Min ($)",
            "final_status": "Status", "final_price": "Price ($)", "total_turns": "Turns"
        })

        # Style function
        def color_status(val):
            color = "#a7f3d0" if val == "Agreed" else "#fca5a5"
            bg = "#064e3b" if val == "Agreed" else "#7f1d1d"
            return f'color: {color}; background-color: {bg}; font-weight: bold;'

        styled_df = df_display.style.map(color_status, subset=['Status'])
        
        st.dataframe(styled_df, use_container_width=True, hide_index=True)
    else:
        st.warning("No records found in database yet.")

# ───────────────────────────────────────────────────────────────
#  TAB 3: ANALYTICS (Plotly Interactive Charts)
# ───────────────────────────────────────────────────────────────
with tab_analytics:
    st.markdown("### 📊 Metrics Visualization")
    recs = fetch_all()
    
    if recs:
        df_stats = pd.DataFrame(recs)
        
        c1, c2 = st.columns(2)
        
        # Pie Chart
        with c1:
            status_counts = df_stats['final_status'].value_counts().reset_index()
            status_counts.columns = ['Status', 'Count']
            
            fig_pie = px.pie(
                status_counts, values='Count', names='Status', 
                title="Success vs. Failure Rate",
                color='Status',
                color_discrete_map={'Agreed': '#00f2fe', 'Failed': '#FF6B6B'},
                hole=0.4
            )
            fig_pie.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_pie, use_container_width=True)
            
        # Bar Chart
        with c2:
            successful = df_stats[df_stats['final_status'] == 'Agreed']
            if not successful.empty:
                # Group by item
                avg_price = successful.groupby('item_name')['final_price'].mean().reset_index()
                fig_bar = px.bar(
                    avg_price, x='item_name', y='final_price', 
                    title="Average Sold Price per Item",
                    text_auto='.2s',
                    color_discrete_sequence=['#FFE66D']
                )
                fig_bar.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig_bar, use_container_width=True)
            else:
                st.info("Not enough successful deals to plot average pricing.")
    else:
        st.warning("Run a simulation first to populate analytics!")

# ───────────────────────────────────────────────────────────────
#  TAB 4: SETTINGS (Editable Prompts)
# ───────────────────────────────────────────────────────────────
with tab_settings:
    st.markdown("### ⚙️ Engine Instructions")
    st.markdown(":blue[Edit the brains of your agents below:]")
    
    col_b, col_s = st.columns(2)
    
    with col_b:
        st.markdown("#### 🛒 Buyer System Prompt")
        new_buyer = st.text_area("Agent Persona", value=st.session_state["buyer_prompt"], height=400, key="b_in")
        
    with col_s:
        st.markdown("#### 🏪 Seller System Prompt")
        new_seller = st.text_area("Agent Persona", value=st.session_state["seller_prompt"], height=400, key="s_in")
        
    if st.button("💾 Save Prompt Overrides"):
        st.session_state["buyer_prompt"] = new_buyer
        st.session_state["seller_prompt"] = new_seller
        st.toast("Prompts saved to session state!", icon="✅")
