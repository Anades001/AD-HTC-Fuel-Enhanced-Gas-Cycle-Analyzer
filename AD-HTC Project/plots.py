import matplotlib.pyplot as plt
import numpy as np

# Configure matplotlib for a modern, industrial tech aesthetic
plt.style.use('dark_background')
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Inter', 'Arial', 'sans-serif']
plt.rcParams['axes.facecolor'] = '#1e2433'
plt.rcParams['figure.facecolor'] = '#1e2433'
plt.rcParams['axes.edgecolor'] = '#a0aec0'
plt.rcParams['grid.color'] = '#2d3748'
plt.rcParams['text.color'] = '#e2e8f0'
plt.rcParams['axes.labelcolor'] = '#e2e8f0'
plt.rcParams['xtick.color'] = '#a0aec0'
plt.rcParams['ytick.color'] = '#a0aec0'

def plot_hs_diagram(steam_res):
    """
    Plots the h-s (Enthalpy-Entropy) diagram for the HTC steam cycle.
    """
    fig, ax = plt.subplots(figsize=(10, 6))
    
    s = steam_res['s_kJ_kgK']
    h = steam_res['h_kJ_kg']
    
    # Append the first state to close the loop
    s_plot = s + [s[0]]
    h_plot = h + [h[0]]
    
    # Plot cycle
    ax.plot(s_plot, h_plot, marker='o', linestyle='-', color='#00d2ff', linewidth=2.5, markersize=8, label='Rankine Cycle Path')
    
    # Annotate states
    labels = ['1 (Pump In)', '2 (Boiler In)', '3 (Turbine In)', '4 (Condenser In)']
    offsets = [(10, -10), (-10, 10), (10, 10), (10, -10)]
    
    for i in range(4):
        ax.annotate(labels[i], (s[i], h[i]), textcoords="offset points", 
                    xytext=offsets[i], ha='center', fontsize=11, fontweight='bold', color='#ffffff')
        
    ax.set_title('h-s Diagram (HTC Steam Cycle)', fontsize=16, fontweight='bold', pad=15)
    ax.set_xlabel('Entropy, s (kJ/kg-K)', fontsize=13)
    ax.set_ylabel('Enthalpy, h (kJ/kg)', fontsize=13)
    
    # Add a subtle grid
    ax.grid(True, linestyle='--', alpha=0.5)
    
    # Add legend
    ax.legend(loc='upper left', frameon=True, facecolor='#1e2433', edgecolor='#00d2ff')
    
    fig.tight_layout()
    return fig

def plot_t_q_diagram(gas_res):
    """
    Plots the T-Ḣ (Temperature vs Heat Transfer Rate) diagram for the Gas Cycle.
    """
    fig, ax = plt.subplots(figsize=(10, 6))
    
    T = gas_res['T_C']
    m_dot = gas_res['m_dot']
    cp_kw = 1.005 # kJ/kg-K
    
    # Process 2-3: Combustion Chamber Heat Addition
    Q_add_total_kw = gas_res['Q_in_kW']
    Q_add_range = np.linspace(0, Q_add_total_kw, 100)
    T_combustion = T[1] + Q_add_range / (m_dot * cp_kw)
    
    # Process 4-Stack: Exhaust Heat Recovery
    T_stack = 120.0
    if T[3] > T_stack:
        Q_recov_total_kw = m_dot * cp_kw * (T[3] - T_stack)
    else:
        Q_recov_total_kw = 0
        
    Q_recov_range = np.linspace(0, Q_recov_total_kw, 100)
    T_hrsg = T[3] - Q_recov_range / (m_dot * cp_kw)
    
    ax.plot(Q_add_range, T_combustion, color='#ff4b4b', linewidth=2.5, label='Combustion Heat Add')
    if Q_recov_total_kw > 0:
        ax.plot(Q_recov_range, T_hrsg, color='#00e676', linewidth=2.5, label='Exhaust Heat Recovery')
        
    ax.set_title('T-Ḣ Diagram (Gas Cycle Heating & Cooling)', fontsize=16, fontweight='bold', pad=15)
    ax.set_xlabel('Heat Transfer Rate, Ḣ (kW)', fontsize=13)
    ax.set_ylabel('Temperature, T (°C)', fontsize=13)
    
    ax.grid(True, linestyle='--', alpha=0.5)
    ax.legend(loc='best', frameon=True, facecolor='#1e2433', edgecolor='#a0aec0')
    
    # Add a fill under the curves for that startup aesthetic
    ax.fill_between(Q_add_range, T_combustion, T[1], color='#ff4b4b', alpha=0.1)
    if Q_recov_total_kw > 0:
        ax.fill_between(Q_recov_range, T_hrsg, T_stack, color='#00e676', alpha=0.1)
    
    fig.tight_layout()
    return fig

def plot_schematic(gas_res=None, steam_res=None):
    """
    Plots a schematic process diagram for the combined system using matplotlib patches.
    """
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.axis('off')
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    
    box_props = dict(boxstyle="round,pad=0.7", facecolor="#1a202c", edgecolor="#ff4b4b", linewidth=2)
    hrsg_props = dict(boxstyle="round,pad=0.7", facecolor="#1a202c", edgecolor="#00e676", linewidth=2)
    steam_props = dict(boxstyle="round,pad=0.7", facecolor="#1a202c", edgecolor="#00d2ff", linewidth=2)
    
    if gas_res is not None and steam_res is not None:
        comp_txt = "Compressor"
        comb_txt = f"Combustor\n{gas_res['Q_in_kW']/1000:.1f} MW"
        gt_txt = "Gas Turbine"
        hrsg_txt = "HRSG"
        st_txt = f"Steam\nTurbine\n{steam_res['W_t_kW']/1000:.1f} MW"
        cond_txt = "Condenser"
        pump_txt = "Pump"
        
        p1_label = f"Air\n{gas_res['T_C'][0]:.0f}°C"
        p2_label = f"({gas_res['T_C'][1]:.0f}°C)"
        p3_label = f"({gas_res['T_C'][2]:.0f}°C)"
        p4_label = f"({gas_res['T_C'][3]:.0f}°C)"
        p_ex_label = f"Exhaust"
        
        p1s_label = f"({steam_res['T_C'][0]:.0f}°C)"
        p2s_label = f"Water\n{steam_res['T_C'][1]:.0f}°C"
        p3s_label = f"Steam\n{steam_res['T_C'][2]:.0f}°C"
        p4s_label = f"({steam_res['T_C'][3]:.0f}°C)"
    else:
        comp_txt = "Compressor"
        comb_txt = "Combustor\n(Fuel In)"
        gt_txt = "Gas Turbine"
        hrsg_txt = "HRSG"
        st_txt = "Steam\nTurbine"
        cond_txt = "Condenser\n(Heat Out)"
        pump_txt = "Pump"
        
        p1_label = 'Air (1)'
        p2_label = '(2)'
        p3_label = '(3)'
        p4_label = '(4)'
        p_ex_label = 'Exhaust'
        
        p1s_label = '(1\')'
        p2s_label = 'Water (2\')'
        p3s_label = 'Steam (3\')'
        p4s_label = '(4\')'

    ax.text(0.2, 0.75, comp_txt, ha="center", va="center", size=12, bbox=box_props, color='white', fontweight='bold')
    ax.text(0.5, 0.75, comb_txt, ha="center", va="center", size=12, bbox=box_props, color='white', fontweight='bold')
    ax.text(0.8, 0.75, gt_txt, ha="center", va="center", size=12, bbox=box_props, color='white', fontweight='bold')
    
    ax.text(0.8, 0.45, hrsg_txt, ha="center", va="center", size=12, bbox=hrsg_props, color='white', fontweight='bold')
    
    ax.text(0.8, 0.15, st_txt, ha="center", va="center", size=12, bbox=steam_props, color='white', fontweight='bold')
    ax.text(0.5, 0.15, cond_txt, ha="center", va="center", size=12, bbox=steam_props, color='white', fontweight='bold')
    ax.text(0.2, 0.15, pump_txt, ha="center", va="center", size=12, bbox=steam_props, color='white', fontweight='bold')
    
    def connect(p1, p2, color='#a0aec0', label='', rad=0.0):
        if rad > 0:
            ax.annotate('', xy=p2, xytext=p1, 
                        arrowprops=dict(facecolor=color, edgecolor=color, arrowstyle='-|>', lw=2, connectionstyle=f"arc3,rad={rad}"))
        else:
            ax.annotate('', xy=p2, xytext=p1, 
                        arrowprops=dict(facecolor=color, edgecolor=color, arrowstyle='-|>', lw=2))
        
        if label:
            mx, my = (p1[0]+p2[0])/2, (p1[1]+p2[1])/2
            if rad > 0:
                my += rad * 0.2
            ax.text(mx, my, label, color='white', fontsize=10, fontweight='bold', ha='center', va='center',
                    bbox=dict(boxstyle="round,pad=0.2", fc="#1e2433", ec="none", alpha=0.8))

    # Gas cycle connections
    connect((0.02, 0.75), (0.1, 0.75), '#ff4b4b', p1_label)
    connect((0.3, 0.75), (0.4, 0.75), '#ff4b4b', p2_label)
    connect((0.6, 0.75), (0.7, 0.75), '#ff4b4b', p3_label)
    connect((0.8, 0.68), (0.8, 0.52), '#ff4b4b', p4_label)
    connect((0.86, 0.45), (0.97, 0.45), '#a0aec0', p_ex_label)
    
    # Steam cycle connections
    connect((0.8, 0.38), (0.8, 0.24), '#00d2ff', p3s_label)
    connect((0.72, 0.15), (0.61, 0.15), '#00d2ff', p4s_label)
    connect((0.39, 0.15), (0.27, 0.15), '#00d2ff', p1s_label)
    connect((0.2, 0.22), (0.74, 0.45), '#00d2ff', p2s_label, rad=0.1)

    fig.tight_layout()
    return fig
