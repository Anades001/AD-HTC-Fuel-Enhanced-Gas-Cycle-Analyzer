import streamlit as st
import pandas as pd
import io
from thermodynamic_model import analyze_combined_cycle
from plots import plot_hs_diagram, plot_t_q_diagram, plot_schematic

# Page configuration
st.set_page_config(layout="wide", page_title="AD-HTC Cycle Analyzer", page_icon="🏭")

# Custom CSS for a modern tech startup aesthetic
st.markdown("""
    <style>
    /* Global styles */
    .block-container { padding-top: 2rem; padding-bottom: 2rem; }
    
    /* Metrics block styling */
    div[data-testid="stMetricValue"] {
        color: #00d2ff;
        font-size: 2.2rem;
        font-weight: 800;
    }
    div[data-testid="stMetricLabel"] {
        color: #a0aec0;
        font-weight: 600;
        letter-spacing: 0.5px;
    }
    div[data-testid="metric-container"] {
        background-color: #1a202c;
        border: 1px solid #2d3748;
        border-radius: 10px;
        padding: 1.5rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
        transition: transform 0.2s;
    }
    div[data-testid="metric-container"]:hover {
        transform: translateY(-5px);
        border-color: #00d2ff;
    }
    
    /* Headers */
    h1 {
        background: -webkit-linear-gradient(45deg, #00d2ff, #3a7bd5);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 900 !important;
        margin-bottom: 1.5rem !important;
    }
    h2, h3 { color: #e2e8f0; font-weight: 700; margin-top: 2rem; }
    
    /* Button styling */
    .stButton>button {
        background: linear-gradient(90deg, #00d2ff 0%, #3a7bd5 100%);
        color: white;
        font-weight: bold;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 2rem;
        transition: opacity 0.3s;
        width: 100%;
        margin-top: 1rem;
    }
    .stButton>button:hover { opacity: 0.8; color: white; }
    
    /* Dataframes */
    .dataframe { font-family: 'Inter', sans-serif; }
    </style>
""", unsafe_allow_html=True)

# ----------------- HEADER -----------------
st.title("🏭 AD-HTC Fuel-Enhanced Gas Cycle Analyzer")
st.markdown("*A next-generation combined thermodynamic system modeling platform.*")
st.divider()

# ----------------- SIDEBAR INPUTS -----------------
with st.sidebar:
    st.header("⚙️ Cycle Configuration")
    
    input_style = st.radio("Input Style", ["Numeric Inputs", "Sliders"], horizontal=True)

    st.subheader("1. Gas Cycle (Brayton)")
    
    # Gas Cycle Inputs
    if input_style == "Sliders":
        m_dot_air = st.slider("Mass flow rate (kg/s)", min_value=1.0, max_value=200.0, value=50.0, step=1.0)
        pr = st.slider("Compressor Pressure Ratio", min_value=5.0, max_value=40.0, value=15.0, step=0.5)
    else:
        m_dot_air = st.number_input("Mass flow rate (kg/s)", min_value=1.0, value=50.0, step=1.0)
        pr = st.number_input("Compressor Pressure Ratio", min_value=5.0, max_value=40.0, value=15.0, step=0.5)
    
    input_mode = st.radio("Heat Addition Control", ["Specify Turbine Inlet Temp (°C)", "Specify Fuel Heat Rate (kW)"])
    if "Temp" in input_mode:
        if input_style == "Sliders":
            t3_c = st.slider("Turbine Inlet Temperature (°C)", min_value=800.0, max_value=1600.0, value=1200.0, step=10.0)
        else:
            t3_c = st.number_input("Turbine Inlet Temperature (°C)", min_value=800.0, max_value=1600.0, value=1200.0, step=10.0)
        q_in_kw = None
    else:
        if input_style == "Sliders":
            q_in_kw = st.slider("Fuel Heat Addition Rate (kW)", min_value=1000.0, max_value=100000.0, value=50000.0, step=1000.0)
        else:
            q_in_kw = st.number_input("Fuel Heat Addition Rate (kW)", min_value=1000.0, value=50000.0, step=1000.0)
        t3_c = None
        
    if input_style == "Sliders":
        t_amb_c = st.slider("Ambient Temperature (°C)", min_value=-20.0, max_value=50.0, value=25.0, step=1.0)
        p_amb_bar = st.slider("Ambient Pressure (bar)", min_value=0.5, max_value=1.5, value=1.013, step=0.01)
    else:
        t_amb_c = st.number_input("Ambient Temperature (°C)", value=25.0)
        p_amb_bar = st.number_input("Ambient Pressure (bar)", value=1.013)
    
    col_c, col_t = st.columns(2)
    with col_c: 
        if input_style == "Sliders":
            eta_c = st.slider("Comp. Eff.", min_value=0.5, max_value=1.0, value=0.85, step=0.01)
        else:
            eta_c = st.number_input("Comp. Eff.", min_value=0.5, max_value=1.0, value=0.85, step=0.01)
    with col_t: 
        if input_style == "Sliders":
            eta_gt = st.slider("GT Eff.", min_value=0.5, max_value=1.0, value=0.88, step=0.01)
        else:
            eta_gt = st.number_input("GT Eff.", min_value=0.5, max_value=1.0, value=0.88, step=0.01)

    st.divider()
    
    st.subheader("2. Steam Cycle (Rankine)")
    
    # Steam Cycle Inputs
    if input_style == "Sliders":
        p_boiler_bar = st.slider("Boiler Pressure (bar)", min_value=10.0, max_value=150.0, value=60.0, step=1.0)
        p_cond_bar = st.slider("Condenser Pressure (bar)", min_value=0.01, max_value=1.0, value=0.08, step=0.01)
    else:
        p_boiler_bar = st.number_input("Boiler Pressure (bar)", min_value=10.0, value=60.0, step=1.0)
        p_cond_bar = st.number_input("Condenser Pressure (bar)", min_value=0.01, max_value=1.0, value=0.08, format="%.3f")
    
    col_st, col_p = st.columns(2)
    with col_st: 
        if input_style == "Sliders":
            eta_st = st.slider("Steam Turb. Eff.", min_value=0.5, max_value=1.0, value=0.85, step=0.01)
        else:
            eta_st = st.number_input("Steam Turb. Eff.", min_value=0.5, max_value=1.0, value=0.85, step=0.01)
    with col_p: 
        if input_style == "Sliders":
            eta_p = st.slider("Pump Eff.", min_value=0.5, max_value=1.0, value=0.80, step=0.01)
        else:
            eta_p = st.number_input("Pump Eff.", min_value=0.5, max_value=1.0, value=0.80, step=0.01)
    
    st.divider()
    analyze_btn = st.button("RUN ANALYSIS")

# ----------------- MAIN CONTENT -----------------



with st.expander("🔍 Explore Other Applied Thermodynamic Processes", expanded=False):
    st.markdown("Summary of other standard thermodynamic modules in Applied Thermodynamics:")
    col_p1, col_p2 = st.columns(2)
    with col_p1:
        st.success("**1. Simple Rankine Cycle**\n\nThe fundamental vapor power cycle without regeneration or reheating.")
        st.success("**2. Otto & Diesel Cycles**\n\nInternal combustion engine models (constant volume vs constant pressure heat addition).")
        st.success("**3. Vapor Compression Refrigeration**\n\nStandard reverse-Rankine cycle used for modern HVAC and refrigeration.")
    with col_p2:
        st.success("**4. Regenerative Rankine Cycle**\n\nIncludes closed and open feedwater heaters to improve efficiency.")
        st.success("**5. Jet Propulsion (Turbojet/Turbofan)**\n\nModified Brayton cycles designed for thrust rather than shaft work.")
        st.success("**6. Absorption Refrigeration Cycle**\n\nUtilizes a heat source rather than an electrical compressor to drive the refrigerant.")

# Process Flow Diagram Placeholder
col_schematic, col_details = st.columns([1, 1.2])

with col_schematic:
    st.markdown("### Process Schematic")
    st.info("💡 **System Overview**: Air is drawn into the Brayton cycle compressor, heated via combustion, and expanded through the gas turbine. The high-temperature exhaust gas then flows into the Heat Recovery Steam Generator (HRSG) to boil water for the Rankine bottoming cycle.")
    schematic_placeholder = st.empty()
    try:
        schematic_placeholder.pyplot(plot_schematic())
    except Exception as e:
        st.warning("Diagram could not be loaded right now.")

if not analyze_btn:
    with col_details:
        st.info("👈 **Configure your cycle parameters in the sidebar and click RUN ANALYSIS to view results here.**")

if analyze_btn:
    with st.spinner("Processing thermodynamic matrices & property interpolations..."):
        # Pack inputs
        gas_params = {
            'pr': pr, 't_amb_c': t_amb_c, 'p_amb_bar': p_amb_bar,
            'm_dot_air': m_dot_air, 'eta_c': eta_c, 'eta_t': eta_gt,
            't3_c': t3_c, 'q_in_kw': q_in_kw
        }
        
        steam_params = {
            'p_boiler_bar': p_boiler_bar, 'p_cond_bar': p_cond_bar,
            'eta_t': eta_st, 'eta_p': eta_p
        }
        
        try:
            gas_res, steam_res, w_net_total, eff_overall = analyze_combined_cycle(gas_params, steam_params)
            
            # Update schematic with dynamic calculated values
            try:
                schematic_placeholder.pyplot(plot_schematic(gas_res, steam_res))
            except Exception as e:
                pass
            
            with col_details:
                tab_metrics, tab_math = st.tabs(["📊 Performance & Plots", "📚 Mathematical Solution"])
                
                with tab_metrics:
                    # --- TOP METRICS ---
                    st.markdown("### System Performance Metrics")
                    m1, m2 = st.columns(2)
                    m1.metric("Overall Efficiency", f"{eff_overall * 100:.2f} %")
                    m2.metric("Total Net Power", f"{w_net_total / 1000:.2f} MW")
                    
                    m3, m4 = st.columns(2)
                    m3.metric("Gas Turbine Power", f"{gas_res['W_net_kW'] / 1000:.2f} MW")
                    m4.metric("Steam Turbine Power", f"{steam_res['W_net_kW'] / 1000:.2f} MW")
                    
                    st.divider()
                    
                    # --- DATA TABLES ---
                    st.markdown("### State Property Subsystems")
                    
                    st.markdown("#### 🔹 Brayton Gas Cycle States")
                    df_gas = pd.DataFrame({
                        "State": [s[1] for s in gas_res['State']],
                        "T (°C)": gas_res['T_C'],
                        "P (bar)": gas_res['P_bar'],
                        "h (kJ/kg)": gas_res['h_kJ_kg']
                    })
                    st.dataframe(df_gas.style.format({"T (°C)": "{:.1f}", "P (bar)": "{:.2f}", "h (kJ/kg)": "{:.1f}"}), use_container_width=True)
                    st.caption(f"**Thermal Input:** {gas_res['Q_in_kW']/1000:.2f} MW | **Cycle Efficiency:** {gas_res['Efficiency']*100:.1f} %")
                    
                    st.markdown("#### 💧 Rankine Steam Cycle States")
                    df_steam = pd.DataFrame({
                        "State": [s[1] for s in steam_res['State']],
                        "T (°C)": steam_res['T_C'],
                        "P (bar)": steam_res['P_bar'],
                        "h (kJ/kg)": steam_res['h_kJ_kg'],
                        "s (kJ/kg-K)": steam_res['s_kJ_kgK']
                    })
                    st.dataframe(df_steam.style.format({"T (°C)": "{:.1f}", "P (bar)": "{:.3f}", "h (kJ/kg)": "{:.1f}", "s (kJ/kg-K)": "{:.3f}"}), use_container_width=True)
                    st.caption(f"**Steam Mass Flow:** {steam_res['m_dot']:.2f} kg/s | **Cycle Efficiency:** {steam_res['Efficiency']*100:.1f} %")
                    
                    st.divider()
                    
                    # --- PLOTS ---
                    st.markdown("### Thermodynamic Visualizations")
                    
                    fig_hs = plot_hs_diagram(steam_res)
                    st.pyplot(fig_hs)
                    
                    # Create a buffer for downloading
                    buf_hs = io.BytesIO()
                    fig_hs.savefig(buf_hs, format="png", bbox_inches='tight', dpi=300)
                    buf_hs.seek(0)
                    st.download_button(
                        label="⬇️ Download h-s Diagram",
                        data=buf_hs,
                        file_name="hs_diagram_steam_cycle.png",
                        mime="image/png",
                        use_container_width=True
                    )
                    
                    st.divider()
                    
                    fig_tq = plot_t_q_diagram(gas_res)
                    st.pyplot(fig_tq)
                    
                    buf_tq = io.BytesIO()
                    fig_tq.savefig(buf_tq, format="png", bbox_inches='tight', dpi=300)
                    buf_tq.seek(0)
                    st.download_button(
                        label="⬇️ Download T-Ḣ Diagram",
                        data=buf_tq,
                        file_name="tq_diagram_gas_cycle.png",
                        mime="image/png",
                        use_container_width=True
                    )
                    
                with tab_math:
                    # --- STEP BY STEP SOLUTION ---
                    st.markdown("### 1. Gas Cycle Analysis (Brayton)")
                    
                    st.markdown(f"**State 1 (Compressor Inlet):**\n"
                                f"* $T_1 = {gas_res['T_C'][0]:.2f} ^\circ C$\n"
                                f"* $P_1 = {gas_res['P_bar'][0]:.2f} \\text{{ bar}}$")
                    
                    st.markdown(f"**State 2 (Compressor Outlet):**\n"
                                f"Using pressure ratio $r_p = {gas_params['pr']}$ and isentropic efficiency $\\eta_c = {gas_params['eta_c']}$:\n"
                                f"* Isentropic compression: $T_{{2s}} = T_1 \cdot r_p^{{\\frac{{\\gamma - 1}}{{\\gamma}}}} = {(gas_res['T_C'][0]+273.15)*gas_params['pr']**0.2857:.2f} \\text{{ K}}$\n"
                                f"* Actual temp $T_2 = T_1 + \\frac{{(T_{{2s}} - T_1)}}{{\\eta_c}} = {gas_res['T_C'][1]:.2f} ^\circ C$\n"
                                f"* Compressor Power $\\dot{{W}}_c = \dot{{m}} C_p \Delta T = {(gas_res['T_C'][1]-gas_res['T_C'][0])*gas_params['m_dot_air']*1.005:.2f} \\text{{ kW}}$")
                    
                    st.markdown(f"**State 3 (Combustion Outlet / Turbine Inlet):**\n"
                                f"* Heat Added $\\dot{{Q}}_{{in}} = {gas_res['Q_in_kW']:.2f} \\text{{ kW}}$\n"
                                f"* Turbine Inlet Temp $T_3 = {gas_res['T_C'][2]:.2f} ^\circ C$")
                    
                    st.markdown(f"**State 4 (Turbine Outlet):**\n"
                                f"Using expansion ratio and $\\eta_t = {gas_params['eta_t']}$:\n"
                                f"* Actual temp $T_4 = T_3 - \\eta_t(T_3 - T_{{4s}}) = {gas_res['T_C'][3]:.2f} ^\circ C$\n"
                                f"* Gas Turbine Power $\\dot{{W}}_t = {(gas_res['T_C'][2]-gas_res['T_C'][3])*gas_params['m_dot_air']*1.005:.2f} \\text{{ kW}}$")
                    
                    st.markdown("---")
                    st.markdown("### 2. Heat Recovery Steam Generator (HRSG)")
                    st.markdown(f"Exhaust gas leaves at $T_4 = {gas_res['T_C'][3]:.2f} ^\circ C$. Assuming a min stack temp of $120 ^\circ C$, thermal energy provided to the steam cycle is:\n"
                                f"* $\\dot{{Q}}_{{HRSG}} = \dot{{m}}_{{air}} C_p (T_4 - T_{{stack}}) = {steam_params['q_in_hrsg_w']/1000:.2f} \\text{{ kW}}$")
                                
                    st.markdown("---")
                    st.markdown("### 3. Steam Cycle Analysis (Rankine)")
                    
                    st.markdown(f"**State 1' (Pump Inlet):** Saturated fluid at $P_{{cond}} = {steam_params['p_cond_bar']} \\text{{ bar}}$\n"
                                f"* $h_1 = {steam_res['h_kJ_kg'][0]:.2f} \\text{{ kJ/kg}}$")
                                
                    st.markdown(f"**State 2' (Boiler Inlet):** Pump up to $P_{{boil}} = {steam_params['p_boiler_bar']} \\text{{ bar}}$\n"
                                f"* $h_2 = h_1 + \\frac{{\\Delta h_s}}{{\\eta_p}} = {steam_res['h_kJ_kg'][1]:.2f} \\text{{ kJ/kg}}$")
                                
                    st.markdown(f"**State 3' (Turbine Inlet):** Heated by HRSG\n"
                                f"* $T_3 = {steam_res['T_C'][2]:.2f} ^\circ C$ (Pinch point delta accounted for)\n"
                                f"* $h_3 = {steam_res['h_kJ_kg'][2]:.2f} \\text{{ kJ/kg}}$\n"
                                f"* Steam mass flow is solved via $\\dot{{m}}_{{steam}} = \\frac{{\\dot{{Q}}_{{HRSG}}}}{{(h_3 - h_2)}} = {steam_res['m_dot']:.3f} \\text{{ kg/s}}$")
                                
                    st.markdown(f"**State 4' (Condenser Inlet):**\n"
                                f"Using isentropic turbine efficiency $\\eta_{{st}} = {steam_params['eta_t']}$:\n"
                                f"* $h_4 = {steam_res['h_kJ_kg'][3]:.2f} \\text{{ kJ/kg}}$\n"
                                f"* Steam Turbine Power $\\dot{{W}}_{{net,steam}} = {steam_res['W_net_kW']:.2f} \\text{{ kW}}$")
                                
                    st.markdown("### 4. Overall Plant Metrics")
                    st.markdown(f"* Total Net Work $= {w_net_total/1000:.2f} \\text{{ MW}}$\n"
                                f"* Overall Efficiency $= \\frac{{W_{{net}}}}{{Q_{{in}}}} = {eff_overall*100:.2f}\\%$")
                    
        except Exception as e:
            st.error(f"⚠️ Calculation Error: {str(e)}")
            st.info("Check if your thermodynamic inputs are physically valid (e.g., turbine inlet temperature too low).")
else:
    st.info("👈 **Configure your cycle parameters in the sidebar and click RUN ANALYSIS to view results.**")
