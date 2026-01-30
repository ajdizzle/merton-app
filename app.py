import streamlit as st
import numpy as np
import pandas as pd
import altair as alt

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="Merton Share & Risk Toolkit", layout="centered")

# --- SESSION STATE INITIALIZATION ---
if 'gamma_final' not in st.session_state: st.session_state.gamma_final = 2.0  
if 'coin_result' not in st.session_state: st.session_state.coin_result = 10.0 
if 'sleep_result' not in st.session_state: st.session_state.sleep_result = 25.0
if 'reverse_result' not in st.session_state: st.session_state.reverse_result = 2.5
if 'wealth_input' not in st.session_state: st.session_state.wealth_input = 1000000.0 # Default $1M

st.title("The Missing Billionaires Toolkit")
st.markdown("A step-by-step engine to calibrate risk and size investments.")

# --- TABS ---
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🪙 Coin Game", 
    "🛌 Sleep Test", 
    "🔍 Rev. Engineer", 
    "⚖️ Risk Calibration", 
    "🧮 Calculator"
])

# ==========================================
# TAB 1: THE COIN FLIP GAME (Assessment)
# ==========================================
with tab1:
    st.header("Step 1: Behavioral Assessment")
    st.markdown("Play 20 rounds. We measure your bet size to find your 'Behavioral Risk Score'.")

    if 'bankroll' not in st.session_state: st.session_state.bankroll = 1000.0
    if 'history' not in st.session_state: st.session_state.history = [] 
    if 'flips_left' not in st.session_state: st.session_state.flips_left = 20
    if 'game_over' not in st.session_state: st.session_state.game_over = False

    col1, col2 = st.columns(2)
    col1.metric("Bankroll", f"${st.session_state.bankroll:,.0f}")
    col2.metric("Flips Left", st.session_state.flips_left)

    if not st.session_state.game_over:
        bet_pct = st.slider("Bet %", 0, 100, 10, key="game_slider") / 100.0
        
        if st.button("Flip Coin 🪙"):
            win = np.random.random() < 0.60
            wager = st.session_state.bankroll * bet_pct
            if win:
                st.session_state.bankroll += wager
                st.session_state.history.append({"Bet": bet_pct, "Result": "WIN"})
            else:
                st.session_state.bankroll -= wager
                st.session_state.history.append({"Bet": bet_pct, "Result": "LOSS"})
            
            st.session_state.flips_left -= 1
            
            if st.session_state.bankroll < 1 or st.session_state.flips_left == 0:
                st.session_state.game_over = True
            st.rerun()
    else:
        # Avoid division by zero if history is empty
        if len(st.session_state.history) > 0:
            avg_bet = np.mean([x['Bet'] for x in st.session_state.history]) * 100
        else:
            avg_bet = 0.0

        st.success(f"Game Over! Average Bet: {avg_bet:.1f}%")
        
        if st.button("👉 Send Score to Calibration"):
            st.session_state.coin_result = float(avg_bet)
            st.toast("Score sent to Calibration Tab!")
            
        if st.button("Reset Game"):
            st.session_state.bankroll = 1000.0
            st.session_state.history = []
            st.session_state.flips_left = 20
            st.session_state.game_over = False
            st.rerun()

# ==========================================
# TAB 2: SLEEP TEST (UPDATED!)
# ==========================================
with tab2:
    st.header("Step 2: The Sleep Test")
    st.markdown("We often underestimate the pain of loss until we see the dollar amount.")
    
    # 1. Enter Total Wealth
    st.subheader("Your Context")
    wealth = st.number_input("Total Investable Assets ($)", min_value=1000, value=int(st.session_state.wealth_input), step=10000, format="%d")
    st.session_state.wealth_input = wealth # Save for other tabs if needed

    st.divider()

    # 2. Slider with Dollar Feedback
    st.subheader("The Stress Test")
    st.markdown("Adjust the slider until you reach the point where you would **panic and sell**.")
    
    drawdown_input = st.slider("Max Tolerable Loss (%)", 5, 90, 25, 5)
    
    # Calculations
    dollar_loss = wealth * (drawdown_input / 100.0)
    remaining_wealth = wealth - dollar_loss
    
    # Display Big Numbers
    c1, c2 = st.columns(2)
    with c1:
        st.error(f"You Lose: -${dollar_loss:,.0f}")
    with c2:
        st.success(f"Remaining: ${remaining_wealth:,.0f}")

    # Gamma Calculation logic
    mkt_vol = 0.18
    excess = 0.05
    implied_vol = (drawdown_input / 100.0) / 2.0
    equity_w = implied_vol / mkt_vol
    
    if equity_w > 0:
        sleep_gamma = excess / (equity_w * (mkt_vol**2))
    else:
        sleep_gamma = 10.0
        
    st.caption(f"This limit implies a Risk Aversion (γ) of **{sleep_gamma:.2f}**.")

    if st.button("👉 Confirm & Send to Calibration"):
        st.session_state.sleep_result = float(drawdown_input)
        st.toast("Sleep Test result sent to Calibration Tab!")

# ==========================================
# TAB 3: REVERSE ENGINEER (Context)
# ==========================================
with tab3:
    st.header("Step 3: Current Portfolio")
    st.markdown("What are you (or the client) *currently* doing?")
    
    curr_equity = st.number_input("Current % in Stocks", 0, 100, 60)
    
    # Calc
    w = curr_equity / 100.0
    if w > 0:
        rev_gamma = 0.05 / (w * (0.18**2))
    else:
        rev_gamma = 10.0
        
    st.metric("Current Implied Gamma", f"{rev_gamma:.2f}")
    
    if st.button("👉 Save for Comparison"):
        st.session_state.reverse_result = float(rev_gamma)
        st.toast("Saved for comparison in Calibration Tab!")

# ==========================================
# TAB 4: RISK CALIBRATION (The Hub)
# ==========================================
with tab4:
    st.header("Step 4: Calibration & Decision")
    
    # --- SECTION A: CALCULATE SAFETY SCORE ---
    st.subheader("A. The Safety Score")
    st.caption("We combine the Coin Game and Sleep Test. You can override these inputs if needed.")
    
    col_c1, col_c2 = st.columns(2)
    
    # Input 1: From Coin Game
    with col_c1:
        in_bet = st.number_input("Avg Bet % (Game)", 0.0, 100.0, st.session_state.coin_result, step=1.0)
        g_coin = 0.20 / (in_bet/100.0) if in_bet > 0 else 10.0
        st.caption(f"Implied γ: {g_coin:.2f}")

    # Input 2: From Sleep Test
    with col_c2:
        in_dd = st.number_input("Max Drawdown % (Sleep)", 0.0, 100.0, st.session_state.sleep_result, step=1.0)
        # Recalc Gamma from saved drawdown %
        i_vol = (in_dd/100.0)/2.0
        w_eq = i_vol/0.18
        g_sleep = 0.05 / (w_eq * (0.18**2)) if w_eq > 0 else 10.0
        st.caption(f"Implied γ: {g_sleep:.2f}")

    # The Logic: Take the MAX (stricter)
    safety_gamma = max(g_coin, g_sleep)
    
    st.success(f"### Recommended Safety Score (γ): {safety_gamma:.2f}")
    st.caption("We use the higher (more conservative) number of the two tests.")
    
    st.divider()
    
    # --- SECTION B: COMPARE & SELECT ---
    st.subheader("B. Select Your Path")
    st.markdown("Compare the **Safety Score** (what you *should* do) vs. **Reverse Engineer** (what you *are* doing).")
    
    current_gamma = st.session_state.reverse_result
    
    # Comparison Table
    col_res1, col_res2 = st.columns(2)
    with col_res1:
        st.metric("Recommended Safety Score", f"{safety_gamma:.2f}")
        rec_alloc = 0.05/(safety_gamma*0.18**2)
        st.caption(f"Implied Allocation: {rec_alloc:.1%}")
        
    with col_res2:
        st.metric("Current Portfolio Score", f"{current_gamma:.2f}")
        curr_alloc = 0.05/(current_gamma*0.18**2)
        st.caption(f"Implied Allocation: {curr_alloc:.1%}")
    
    # Selection
    choice = st.radio("Which profile do you want to use for the Calculator?", 
                      ["Use Recommended Safety Score", "Use Current Portfolio Score"])
    
    if st.button("🚀 Update Calculator"):
        if choice == "Use Recommended Safety Score":
            st.session_state.gamma_final = float(safety_gamma)
        else:
            st.session_state.gamma_final = float(current_gamma)
        st.toast(f"Calculator updated with Gamma: {st.session_state.gamma_final:.2f}")

# ==========================================
# TAB 5: MERTON CALCULATOR
# ==========================================
with tab5:
    st.header("Step 5: The Calculator")
    
    # Inputs
    c1, c2 = st.columns(2)
    with c1:
        mu = st.number_input("Exp. Return (μ)", value=0.07, format="%.2f")
        r = st.number_input("Risk-Free Rate (r)", value=0.04, format="%.2f")
    with c2:
        sigma = st.number_input("Volatility (σ)", value=0.18, format="%.2f")
        # THIS VALUE IS SET BY TAB 4
        gamma = st.number_input("Risk Aversion (γ)", value=st.session_state.gamma_final, format="%.2f")

    # Math
    excess = mu - r
    var = sigma**2
    merton = excess / (gamma * var) if gamma > 0 else 0
    
    st.divider()
    st.subheader(f"Optimal Allocation: :blue[{merton:.1%}]")
    
    # Chart
    g_range = np.linspace(1, 10, 100)
    allocs = [excess/(g*var) for g in g_range]
    
    base = alt.Chart(pd.DataFrame({'Gamma': g_range, 'Alloc': allocs})).mark_line().encode(
        x='Gamma', y=alt.Y('Alloc', axis=alt.Axis(format='%'))
    )
    pt = alt.Chart(pd.DataFrame({'Gamma': [gamma], 'Alloc': [merton]})).mark_point(color='red', size=150, filled=True).encode(
        x='Gamma', y='Alloc'
    )
    st.altair_chart((base+pt).interactive(), use_container_width=True)