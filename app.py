import streamlit as st
import numpy as np
import pandas as pd
import urllib.parse
import random
import altair as alt

# --- CONFIGURATION ---
CONTACT_EMAIL = "projectverus@gmail.com"
APP_TITLE = "The Goldilocks Gauge"
APP_SUBTITLE = "Finding Your Risk Measurement That Is 'Just Right' 🐻"

# --- HELPER FUNCTIONS ---

def calculate_merton_share(mu, r, sigma, gamma):
    """
    Calculates the optimal allocation to risky assets (Merton Share).
    Formula: f* = (Expected Return - Risk Free) / (Risk Aversion * Variance)
    """
    if gamma <= 0 or sigma <= 0: return 0
    variance = sigma ** 2
    share = (mu - r) / (gamma * variance)
    return max(0, min(share, 2.0)) # Cap leverage at 2x

def calculate_implied_gamma(share, mu, r, sigma):
    """
    Reverse engineers Risk Aversion (Gamma) from a current allocation.
    """
    if share <= 0 or sigma <= 0: return 10.0 # Max risk aversion
    variance = sigma ** 2
    gamma = (mu - r) / (share * variance)
    return gamma

def get_kelly_gamma(bet_pct, edge):
    """
    Derives Gamma from a bet size using Kelly Criterion logic.
    """
    if bet_pct <= 0.01: return 10.0 # Cap max aversion
    return edge / bet_pct

def clean_input_to_float(val):
    """
    Cleans a text input (removing $ and ,) to return a float.
    Returns 0.0 if invalid.
    """
    try:
        # Remove common currency symbols and whitespace
        clean_str = str(val).replace('$', '').replace(',', '').strip()
        return float(clean_str)
    except ValueError:
        return 0.0

# --- TAB 1: COIN GAME (20 Flip Simulation) ---
def tab_coin_game():
    st.header("🪙 The Coin Flip Challenge")
    st.markdown("""
    **The Rules:** 1. We will flip a coin **20 times**.
    2. **Heads (60% chance):** You win your bet. **Tails (40% chance):** You lose your bet.
    3. For each flip, use the slider to decide what **% of your current wealth** you want to risk.
    """)

    # Initialize Session State for the Game
    if 'coin_flips_count' not in st.session_state:
        st.session_state.coin_flips_count = 0
        st.session_state.coin_wealth = 1000.0 # Starting imaginary wealth
        st.session_state.coin_history = [] # Stores (bet_pct, result, new_wealth)
        st.session_state.coin_gammas = [] # Stores implied gamma per flip
        st.session_state.coin_game_over = False

    # --- GAME UI ---
    if not st.session_state.coin_game_over:
        
        # Dashboard
        c1, c2 = st.columns(2)
        c1.metric("Current Bankroll", f"${st.session_state.coin_wealth:,.2f}")
        c2.write(f"**Flip {st.session_state.coin_flips_count + 1} / 20**")
        st.progress(st.session_state.coin_flips_count / 20)

        st.markdown("---")

        # THE SLIDER
        bet_pct = st.slider(
            "How much of your bankroll do you want to bet?", 
            min_value=0, 
            max_value=100, 
            value=10, 
            step=1, 
            format="%d%%",
            key="current_bet_slider"
        )
        
        # Show exact dollar amount being risked
        risk_amount = st.session_state.coin_wealth * (bet_pct / 100.0)
        st.caption(f"You are betting **${risk_amount:,.2f}** on this flip.")
        
        if st.button("FLIP COIN 🪙", type="primary"):
            # 1. Run Logic
            is_heads = random.random() < 0.60
            bet_amount = risk_amount
            
            if is_heads:
                st.session_state.coin_wealth += bet_amount
                result_str = "HEADS (+Win)"
            else:
                st.session_state.coin_wealth -= bet_amount
                result_str = "TAILS (-Loss)"
            
            # 2. Calculate Implied Gamma for this move (Edge is 0.20)
            turn_gamma = get_kelly_gamma(bet_pct/100.0, 0.20)
            
            # 3. Update History
            st.session_state.coin_flips_count += 1
            st.session_state.coin_history.append({
                "Flip": st.session_state.coin_flips_count,
                "Bet %": f"{bet_pct}%",
                "Result": result_str,
                "Bankroll": f"${st.session_state.coin_wealth:,.2f}"
            })
            st.session_state.coin_gammas.append(turn_gamma)

            # 4. Check Game Over
            if st.session_state.coin_flips_count >= 20:
                st.session_state.coin_game_over = True
            
            st.rerun()

    # --- GAME OVER / RESULTS UI ---
    else:
        st.success("✅ Simulation Complete!")
        
        # Calculate Final Average Gamma
        avg_gamma = np.mean(st.session_state.coin_gammas)
        st.session_state['score_coin'] = avg_gamma # Save to global

        col1, col2 = st.columns(2)
        with col1:
            st.metric("Final Bankroll", f"${st.session_state.coin_wealth:,.2f}")
        with col2:
            st.metric("Implied Risk Aversion", f"{avg_gamma:.2f}")

        st.subheader("Flip History")
        df_hist = pd.DataFrame(st.session_state.coin_history)
        st.dataframe(df_hist, use_container_width=True)

        if st.button("Restart Game"):
            st.session_state.coin_flips_count = 0
            st.session_state.coin_wealth = 1000.0
            st.session_state.coin_history = []
            st.session_state.coin_gammas = []
            st.session_state.coin_game_over = False
            st.rerun()

# --- TAB 2: SLEEP TEST (Dollar Values) ---
def tab_sleep_test():
    st.header("😴 The Sleep Test")
    st.markdown("It is easy to be aggressive when numbers are percentages. It is harder when they are **real dollars**.")

    # 1. Text Input for Formatting (Allows commas and $)
    wealth_input = st.text_input(
        "Enter your Total Liquid Wealth ($):", 
        value="1,000,000", 
        key="sleep_wealth_text"
    )
    
    # 2. Clean the input for math
    total_wealth = clean_input_to_float(wealth_input)

    # 3. Check for valid input
    if total_wealth == 0:
        st.error("Please enter a valid number (e.g. 1,000,000)")
        return

    st.markdown("---")
    st.subheader("Find Your Breaking Point")
    
    # Slider: Drawdown
    drawdown_pct = st.slider("Max Tolerable Drop (%)", 5, 60, 20, step=5, key="sleep_drawdown")
    
    # Calculations
    loss_amount = total_wealth * (drawdown_pct / 100.0)
    remaining_wealth = total_wealth - loss_amount

    # Display Big Numbers
    c1, c2 = st.columns(2)
    c1.metric("Paper Loss", f"-${loss_amount:,.0f}", delta_color="inverse")
    c2.metric("Remaining Value", f"${remaining_wealth:,.0f}")

    # Rhetoric
    st.warning(f"""
    **Consider this carefully:**
    If you woke up and saw your account down **${loss_amount:,.0f}**, would you be able to sleep? 
    
    More importantly, would you **sell** to stop the pain? 
    If the answer is "Yes," this is your limit. Crossing this line usually leads to selling at the bottom, which destroys long-term wealth.
    """)
    
    # Calculate Score: Gamma = 1 / (2 * Drawdown)
    dd_decimal = drawdown_pct / 100.0
    implied_gamma = 1 / (2 * dd_decimal)
    st.session_state['score_sleep'] = implied_gamma
    
    st.caption(f"Implied Risk Aversion Score: **{implied_gamma:.2f}**")

# --- TAB 3: REVERSE ENGINEER ---
def tab_reverse_engineer():
    st.header("🔍 Reverse Engineer")
    st.markdown("What does your **current** portfolio say about your risk tolerance?")
    
    equity_pct = st.slider("Percent in Equities (Stocks)", 0, 100, 60, key="rev_equity")
    st.metric("Implied Bond Allocation", f"{100-equity_pct}%")

    r_free = 0.04
    mu_market = 0.08 
    sigma_market = 0.16 
    
    share = equity_pct / 100.0
    gamma = calculate_implied_gamma(share, mu_market, r_free, sigma_market)
    
    st.session_state['score_reverse'] = gamma
    st.success(f"Current Portfolio Implied Score: **{gamma:.2f}**")

# --- TAB 4: RISK CALIBRATION (Logic Update) ---
def tab_risk_calibration():
    st.header("🎯 The Goldilocks Calibration")
    
    # 1. Retrieve Scores
    s_coin = st.session_state.get('score_coin', 2.5)
    s_sleep = st.session_state.get('score_sleep', 2.5)
    s_portfolio = st.session_state.get('score_reverse', 2.5)
    
    # 2. Logic: "Least Risk Seeking" means HIGHEST Gamma score
    behavioral_score = max(s_coin, s_sleep) 
    
    # 3. Display Comparison
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("🧠 Behavioral")
        st.write("Based on how you act (Coin) and feel (Sleep).")
        st.metric("Coin Score", f"{s_coin:.2f}")
        st.metric("Sleep Score", f"{s_sleep:.2f}")
        st.info(f"Conservative Behavioral Score: **{behavioral_score:.2f}**")
        
    with col2:
        st.subheader("💼 Financial")
        st.write("Based on how you are currently invested.")
        st.metric("Portfolio Score", f"{s_portfolio:.2f}")

    st.markdown("---")
    st.subheader("Choose Your Gauge")
    st.write("Which metric should we use to drive the optimization tools?")

    choice = st.radio(
        "Select Source:",
        ("Use Behavioral Score (Recommended)", "Use Current Portfolio Score"),
        index=0,
        key="calib_choice"
    )

    if choice == "Use Behavioral Score (Recommended)":
        final_gamma = behavioral_score
    else:
        final_gamma = s_portfolio

    # SAVE CHOSEN SCORE TO GLOBAL STATE
    st.session_state['risk_gamma'] = final_gamma
    
    st.success(f"✅ **Locked In Risk Score: {final_gamma:.2f}**")

# --- TAB 5: MERTON CALCULATOR (Chart Added + Renamed) ---
def tab_merton_calculator():
    st.header("🧮 Merton Optimal Position Sizing")
    
    gamma = st.session_state.get('risk_gamma', 2.5)
    st.info(f"Using Locked Score: **{gamma:.2f}**")
    
    # Inputs
    c1, c2 = st.columns(2)
    with c1:
        mu = st.number_input("Expected Market Return (%)", value=8.0, key="merton_mu") / 100
        r = st.number_input("Risk Free Rate (%)", value=4.0, key="merton_r") / 100
    with c2:
        sigma = st.number_input("Market Volatility (%)", value=16.0, key="merton_sigma") / 100
        
    # User Calculation
    user_share = calculate_merton_share(mu, r, sigma, gamma)
    
    # --- CHART GENERATION ---
    st.markdown("### The Curve")
    
    # 1. Generate Data for the Curve (Gamma 1.0 to 10.0)
    gamma_range = np.linspace(1.0, 10.0, 100)
    allocations = [calculate_merton_share(mu, r, sigma, g) for g in gamma_range]
    
    chart_data = pd.DataFrame({
        'Gamma': gamma_range,
        'Allocation': allocations
    })
    
    # 2. Create User Point Data
    user_point = pd.DataFrame({
        'Gamma': [gamma],
        'Allocation': [user_share]
    })

    # 3. Build Altair Chart
    # The Line
    line = alt.Chart(chart_data).mark_line(color='#60a5fa', strokeWidth=3).encode(
        x=alt.X('Gamma', title='Risk Aversion (Gamma)'),
        y=alt.Y('Allocation', title='Optimal Allocation %', axis=alt.Axis(format='%')),
        tooltip=[
            alt.Tooltip('Gamma', format='.1f'), 
            alt.Tooltip('Allocation', format='.1%')
        ]
    )
    
    # The User Dot
    point = alt.Chart(user_point).mark_circle(color='#ef4444', size=200, opacity=1).encode(
        x='Gamma',
        y='Allocation',
        tooltip=[
            alt.Tooltip('Gamma', title='Your Risk Score'), 
            alt.Tooltip('Allocation', title='Your Allocation', format='.1%')
        ]
    )

    # Combine
    final_chart = (line + point).properties(height=350)
    
    st.altair_chart(final_chart, use_container_width=True)
    
    # Final Metric Display (DROPPED "EQUITY")
    st.metric("Optimal Allocation", f"{user_share*100:.1f}%")


# --- TAB 6: CONCENTRATION CRUSHER (Fully Aligned with Haghani & White) ---
def tab_selldown_calculator():
    st.header("⚖️ Concentration Crusher")
    st.markdown("Weighing the **Cost of Taxes** vs. the **Cost of Risk** over time.")

    # 1. Get Gamma
    gamma = st.session_state.get('risk_gamma', 2.5)
    st.info(f"Optimizing based on Risk Aversion: **{gamma:.2f}**")

    # 2. Get Total Wealth (Try to pull from Sleep Test)
    default_wealth = "1,000,000"
    if 'sleep_wealth_text' in st.session_state:
        default_wealth = st.session_state['sleep_wealth_text']

    # 3. Inputs
    col_details, col_market = st.columns(2)
    with col_details:
        st.subheader("The Concentrated Position")
        
        pos_val_input = st.text_input("Position Value ($)", value="1,000,000", key="selldown_pos_val_text")
        position_value = clean_input_to_float(pos_val_input)
        
        total_wealth_input = st.text_input("Total Liquid Wealth ($)", value=default_wealth, key="selldown_total_wealth")
        total_wealth = clean_input_to_float(total_wealth_input)
        
        if position_value > total_wealth:
            st.warning("⚠️ Position > Total Wealth. Adjusting Total Wealth.")
            total_wealth = position_value

        unrealized_gain_pct = st.number_input("Unrealized Gain (%)", value=90.0, key="selldown_gain") / 100.0
        stock_vol = st.number_input("Stock Volatility (%)", value=40.0, key="selldown_stock_vol") / 100.0
        # NEW: Dividend Yield
        div_yield = st.number_input("Dividend Yield (%)", value=1.0, step=0.5, key="selldown_div") / 100.0
        tax_rate = st.number_input("Tax Rate (%)", value=24.0, key="selldown_tax") / 100.0
        
    with col_market:
        st.subheader("The Alternative (Market)")
        market_return = st.number_input("Expected Market Return (%)", value=8.0, key="selldown_market_return") / 100.0
        stock_return = st.number_input("Expected Stock Return (%)", value=8.0, key="selldown_stock_return") / 100.0 
        market_vol = st.number_input("Market Volatility (%)", value=16.0, key="selldown_market_vol") / 100.0
        correlation = st.number_input("Correlation to Market", value=0.5, step=0.1, min_value=-1.0, max_value=1.0, key="selldown_corr")
        
        # NEW: Time Horizon
        horizon = st.slider("Time Horizon (Years)", min_value=1, max_value=30, value=10, key="selldown_horizon")

    # Derived Values
    outside_wealth = total_wealth - position_value
    
    # Display Concentration
    if total_wealth > 0:
        concentration_pct = (position_value / total_wealth) * 100
        st.progress(concentration_pct / 100, text=f"Concentration: {concentration_pct:.1f}% of Liquid Wealth")

    # 4. OPTIMIZATION LOOP
    best_utility = -9999999
    best_sell_pct = 0.0
    
    # Check 0 to 100 in steps of 1%
    for i in range(101):
        sell_pct = i / 100.0
        
        # --- A. IMMEDIATE ACTION ---
        # Value kept in stock
        val_kept = position_value * (1 - sell_pct)
        
        # Cash generated after tax
        val_sold_gross = position_value * sell_pct
        tax_hit = val_sold_gross * unrealized_gain_pct * tax_rate
        val_sold_net = val_sold_gross - tax_hit
        
        # Starting Portfolio for the Horizon
        start_portfolio = outside_wealth + val_kept + val_sold_net
        
        if start_portfolio <= 0: continue

        # Weights
        w_stock = val_kept / start_portfolio
        w_market = (outside_wealth + val_sold_net) / start_portfolio
        
        # --- B. ANNUAL DYNAMICS ---
        # Return: We must account for tax drag on dividends for the stock portion
        # Stock Return After Tax = (Price_Appreciation) + (Dividend * (1 - Tax))
        # Assuming Price_Appreciation = Total_Return - Dividend
        stock_appreciation = stock_return - div_yield
        stock_ret_after_tax = stock_appreciation + (div_yield * (1 - tax_rate))
        
        # Portfolio Expected Return (After annual tax drag)
        port_ret = (w_stock * stock_ret_after_tax) + (w_market * market_return)
        
        # Portfolio Variance
        var_p = (w_stock**2 * stock_vol**2) + \
                (w_market**2 * market_vol**2) + \
                (2 * w_stock * w_market * stock_vol * market_vol * correlation)
        
        # --- C. UTILITY AT HORIZON (T) ---
        # We project wealth T years forward: W_T = W_0 * (1 + r)^T
        # Then calculate Utility of that terminal wealth
        
        # Certainty Equivalent Rate (Annual)
        ce_rate = port_ret - (0.5 * gamma * var_p)
        
        # Expected Wealth Factor over Horizon
        growth_factor = (1 + ce_rate) ** horizon
        
        # Total Utility Score (Wealth * Growth)
        # Note: We scale by the initial "Wealth Preservation Ratio" (the tax hit impact)
        # implicitly because 'start_portfolio' already has the tax hit deducted.
        utility = start_portfolio * growth_factor
        
        if utility > best_utility:
            best_utility = utility
            best_sell_pct = sell_pct

    # 5. RESULTS DISPLAY
    st.markdown("---")
    st.subheader("🏆 The Optimal Strategy")
    
    amount_to_sell = position_value * best_sell_pct
    amount_to_keep = position_value * (1 - best_sell_pct)
    estimated_tax = amount_to_sell * unrealized_gain_pct * tax_rate
    
    if best_sell_pct == 0:
        st.warning("### Recommendation: HOLD EVERYTHING")
        st.write(f"Over {horizon} years, the tax loan value exceeds the risk cost.")
    elif best_sell_pct == 1.0:
        st.success("### Recommendation: SELL EVERYTHING")
        st.write(f"The compounding risk drag over {horizon} years is too dangerous.")
    else:
        st.success(f"### Recommendation: SELL {best_sell_pct*100:.0f}%")
        st.write("Partial diversification balances the tax hit against long-term safety.")

    c1, c2, c3 = st.columns(3)
    c1.metric("Amount to Sell", f"${amount_to_sell:,.0f}")
    c2.metric("Amount to Keep", f"${amount_to_keep:,.0f}")
    c3.metric("Estimated Tax Bill", f"${estimated_tax:,.0f}", delta_color="inverse")

    # 6. EMAIL
    subject = f"Goldilocks Analysis: Sell {best_sell_pct*100:.0f}%"
    body = f"""
Goldilocks Gauge Result

Recommendation: Sell {best_sell_pct*100:.0f}% of the concentrated position.

Context:
- Total Wealth: ${total_wealth:,.0f}
- Position Value: ${position_value:,.0f}
- Horizon: {horizon} Years

Inputs:
- Risk Aversion: {gamma}
- Dividend Yield: {div_yield*100}%
- Tax Rate: {tax_rate*100}%

Action Plan:
- Sell: ${amount_to_sell:,.0f}
- Pay Tax: ${estimated_tax:,.0f}
- Reinvest Net Proceeds into Diversified Market.
    """
    
    safe_subject = urllib.parse.quote(subject)
    safe_body = urllib.parse.quote(body)
    mailto_link = f"mailto:{CONTACT_EMAIL}?subject={safe_subject}&body={safe_body}"

    st.markdown(f"""
    <div style="text-align: center; margin-top: 20px;">
        <a href="{mailto_link}" target="_blank" style="background-color: #333; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; font-weight: bold;">
            📧 Email Action Plan to Project Verus
        </a>
    </div>
    """, unsafe_allow_html=True)

# --- MAIN APP ---

def main():
    st.set_page_config(page_title=APP_TITLE, layout="wide", page_icon="🐻")
    
    st.title(APP_TITLE)
    st.markdown(f"**{APP_SUBTITLE}**")
    
    # Initialize Defaults
    if 'risk_gamma' not in st.session_state: st.session_state['risk_gamma'] = 2.5
    if 'score_coin' not in st.session_state: st.session_state['score_coin'] = 2.5
    if 'score_sleep' not in st.session_state: st.session_state['score_sleep'] = 2.5
    if 'score_reverse' not in st.session_state: st.session_state['score_reverse'] = 2.5

    # Define Tabs
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "Coin Game", 
        "Sleep Test", 
        "Reverse Engineer", 
        "Risk Calibration", 
        "Position Sizing",
        "Concentration Crusher"
    ])

    with tab1: tab_coin_game()
    with tab2: tab_sleep_test()
    with tab3: tab_reverse_engineer()
    with tab4: tab_risk_calibration()
    with tab5: tab_merton_calculator()
    with tab6: tab_selldown_calculator()

if __name__ == "__main__":
    main()
