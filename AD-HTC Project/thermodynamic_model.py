import numpy as np
import CoolProp.CoolProp as CP

class GasCycle:
    def __init__(self, pr, t_amb_c, p_amb_bar, m_dot_air, eta_c, eta_t, t3_c=None, q_in_kw=None):
        self.pr = pr
        self.t1 = t_amb_c + 273.15
        self.p1 = p_amb_bar * 1e5  # Pa
        self.m_dot = m_dot_air
        self.eta_c = eta_c
        self.eta_t = eta_t
        
        self.cp = 1005.0  # J/kg-K for air
        self.gamma = 1.4
        
        self.t3_input = t3_c
        self.q_in_input = q_in_kw

    def analyze(self):
        # State 1: Compressor inlet
        self.p2 = self.p1 * self.pr
        
        # State 2: Compressor outlet
        t2s = self.t1 * (self.pr)**((self.gamma - 1) / self.gamma)
        self.t2 = self.t1 + (t2s - self.t1) / self.eta_c
        
        # State 3: Turbine inlet & Heat Addition
        self.p3 = self.p2 # Isobaric combustion
        
        if self.t3_input is not None:
            self.t3 = self.t3_input + 273.15
            self.q_in = self.m_dot * self.cp * (self.t3 - self.t2) # in Watts
        elif self.q_in_input is not None:
            self.q_in = self.q_in_input * 1000 # convert kW to W
            self.t3 = self.t2 + self.q_in / (self.m_dot * self.cp)
        else:
            raise ValueError("Either T3 or Q_in must be provided.")
            
        # State 4: Turbine outlet
        self.p4 = self.p1 # Isobaric exhaust
        t4s = self.t3 / (self.pr)**((self.gamma - 1) / self.gamma)
        self.t4 = self.t3 - self.eta_t * (self.t3 - t4s)
        
        # Work and Efficiency
        self.w_c = self.m_dot * self.cp * (self.t2 - self.t1)
        self.w_t = self.m_dot * self.cp * (self.t3 - self.t4)
        self.w_net = self.w_t - self.w_c
        
        self.efficiency = self.w_net / self.q_in if self.q_in > 0 else 0
        
        # Calculate specific enthalpies for the gas (based on Cp*T)
        h1 = self.cp * self.t1
        h2 = self.cp * self.t2
        h3 = self.cp * self.t3
        h4 = self.cp * self.t4
        
        return {
            'State': [(1, 'Compressor In'), (2, 'Compressor Out'), (3, 'Turbine In'), (4, 'Turbine Out')],
            'T_C': [self.t1 - 273.15, self.t2 - 273.15, self.t3 - 273.15, self.t4 - 273.15],
            'P_bar': [self.p1/1e5, self.p2/1e5, self.p3/1e5, self.p4/1e5],
            'h_kJ_kg': [h1/1000, h2/1000, h3/1000, h4/1000],
            'W_net_kW': self.w_net / 1000,
            'Q_in_kW': self.q_in / 1000,
            'Efficiency': self.efficiency,
            'm_dot': self.m_dot
        }

class SteamCycle:
    def __init__(self, p_boiler_bar, p_cond_bar, eta_t, eta_p, q_in_hrsg_w, t_gas_exhaust_k):
        self.p_boil = p_boiler_bar * 1e5
        self.p_cond = p_cond_bar * 1e5
        self.eta_t = eta_t
        self.eta_p = eta_p
        self.q_hrsg = q_in_hrsg_w
        self.t_gas_exhaust = t_gas_exhaust_k

    def analyze(self):
        # CoolProp expects Pressure in Pa, Enthalpy in J/kg, Entropy in J/kg-K
        
        # State 1: Pump inlet (Saturated liquid at P_cond)
        h1 = CP.PropsSI('H', 'P', self.p_cond, 'Q', 0, 'Water')
        s1 = CP.PropsSI('S', 'P', self.p_cond, 'Q', 0, 'Water')
        t1 = CP.PropsSI('T', 'P', self.p_cond, 'Q', 0, 'Water')
        
        # State 2: Pump outlet
        h2s = CP.PropsSI('H', 'P', self.p_boil, 'S', s1, 'Water')
        h2 = h1 + (h2s - h1) / self.eta_p
        s2 = CP.PropsSI('S', 'P', self.p_boil, 'H', h2, 'Water')
        t2 = CP.PropsSI('T', 'P', self.p_boil, 'H', h2, 'Water')
        
        w_p_spec = h2 - h1
        
        # State 3: Turbine inlet (Heated by HRSG)
        # We assume a pinch point temperature difference of 15 K
        pinch_point = 15.0
        t3 = self.t_gas_exhaust - pinch_point
        t_sat_boil = CP.PropsSI('T', 'P', self.p_boil, 'Q', 1, 'Water')
        
        # Ensure the steam is at least slightly superheated
        if t3 <= t_sat_boil:
            t3 = t_sat_boil + 5.0
            
        h3 = CP.PropsSI('H', 'P', self.p_boil, 'T', t3, 'Water')
        s3 = CP.PropsSI('S', 'P', self.p_boil, 'T', t3, 'Water')
        
        # Energy balance for HRSG: Q_hrsg = m_dot_steam * (h3 - h2)
        dh_steam = h3 - h2
        m_dot_steam = self.q_hrsg / dh_steam if dh_steam > 0 else 0
        
        self.w_p = m_dot_steam * w_p_spec
        
        # State 4: Turbine outlet (Condenser inlet)
        h4s = CP.PropsSI('H', 'P', self.p_cond, 'S', s3, 'Water')
        h4 = h3 - self.eta_t * (h3 - h4s)
        s4 = CP.PropsSI('S', 'P', self.p_cond, 'H', h4, 'Water')
        t4 = CP.PropsSI('T', 'P', self.p_cond, 'H', h4, 'Water')
        
        self.w_t = m_dot_steam * (h3 - h4)
        
        self.w_net = self.w_t - self.w_p
        self.efficiency = self.w_net / self.q_hrsg if self.q_hrsg > 0 else 0
        
        return {
            'State': [(1, 'Pump In'), (2, 'Boiler In'), (3, 'Turbine In'), (4, 'Condenser In')],
            'T_C': [t1 - 273.15, t2 - 273.15, t3 - 273.15, t4 - 273.15],
            'P_bar': [self.p_cond/1e5, self.p_boil/1e5, self.p_boil/1e5, self.p_cond/1e5],
            'h_kJ_kg': [h1/1000, h2/1000, h3/1000, h4/1000],
            's_kJ_kgK': [s1/1000, s2/1000, s3/1000, s4/1000],
            'W_net_kW': self.w_net / 1000,
            'W_t_kW': self.w_t / 1000,
            'W_p_kW': self.w_p / 1000,
            'Efficiency': self.efficiency,
            'm_dot': m_dot_steam
        }

def analyze_combined_cycle(gas_params, steam_params):
    # Run Gas Cycle Model
    gas = GasCycle(**gas_params)
    gas_res = gas.analyze()
    
    # Calculate heat transfer to Steam Cycle via HRSG
    # Using a minimum stack temperature of 120 C to prevent acid condensation
    t_stack_min_c = 120.0
    t_stack_k = t_stack_min_c + 273.15
    gas_t4_k = gas_res['T_C'][3] + 273.15
    
    # Q_hrsg = m_dot_gas * cp_gas * (T4_gas - T_stack)
    if gas_t4_k > t_stack_k:
        q_hrsg_w = gas_res['m_dot'] * gas.cp * (gas_t4_k - t_stack_k)
    else:
        q_hrsg_w = 0.0
        
    # Inject HRSG parameters into steam parameters
    steam_params['q_in_hrsg_w'] = q_hrsg_w
    steam_params['t_gas_exhaust_k'] = gas_t4_k
    
    # Run Steam Cycle Model
    steam = SteamCycle(**steam_params)
    steam_res = steam.analyze()
    
    # Overall Combined Cycle calculations
    w_net_total_kw = gas_res['W_net_kW'] + steam_res['W_net_kW']
    q_in_total_kw = gas_res['Q_in_kW']
    efficiency_overall = w_net_total_kw / q_in_total_kw if q_in_total_kw > 0 else 0
    
    return gas_res, steam_res, w_net_total_kw, efficiency_overall
