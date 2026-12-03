# import os
# import glob
# import json
# import pandas as pd
# import numpy as np
# import matplotlib.pyplot as plt
# import warnings
# from concurrent.futures import ProcessPoolExecutor, as_completed
# import multiprocessing

# # Plotting configuration
# plt.rcParams.update({'font.size': 14})
# warnings.filterwarnings('ignore')

# # ==========================================
# # CONFIGURATION
# # ==========================================
# JSON_DATA_DIR = './nldas_station_reports_sequential/yearly_checkpoints_ALL'
# STATION_DIR = '/discover/nobackup/cmbreen/datacenters/uscrn_independent_data'
# OUTPUT_DIR = './nldas_break_investigation'
# os.makedirs(OUTPUT_DIR, exist_ok=True)

# TARGET_STATES = ['TX', 'VA']

# # ==========================================
# # HELPER FUNCTIONS
# # ==========================================
# def calc_psychrometrics(df, source='station'):
#     """Calculates psychrometrics, including Dew Point (Td_C) specifically requested by Neelam."""
#     # Saturation vapor pressure
#     e_s = 6.112 * np.exp((17.67 * df['T_C']) / (df['T_C'] + 243.5))
    
#     if source == 'nldas':
#         p_hpa = df['P_hPa'] if 'P_hPa' in df.columns else 1013.25
#         e = (df['Q_kg_kg'] * p_hpa) / (0.622 + 0.378 * df['Q_kg_kg'])
#         df['RH_derived'] = np.clip(100.0 * (e / e_s), 0, 100)
#         df['RH_used'] = df['RH_derived']
        
#     elif source == 'station':
#         p_hpa = 1013.25  
#         e = e_s * (df['RH_obs'] / 100.0)
#         df['Q_derived'] = (0.622 * e) / (p_hpa - 0.378 * e)
#         df['Q_kg_kg'] = df['Q_derived'] 
#         df['RH_used'] = df['RH_obs']
        
#     # Enthalpy
#     df['Enthalpy_kJ_kg'] = 1.006 * df['T_C'] + df['Q_kg_kg'] * (2501 + 1.86 * df['T_C'])
    
#     # Calculate Dew Point (Td) using Magnus-Tetens approximation
#     # alpha = ln(RH/100) + (17.27 * T) / (237.3 + T)
#     # Td = (237.3 * alpha) / (17.27 - alpha)
#     # Adding a small clip to RH to prevent log(0)
#     rh_safe = np.clip(df['RH_used'], 0.1, 100.0)
#     alpha = np.log(rh_safe / 100.0) + (17.27 * df['T_C']) / (237.3 + df['T_C'])
#     df['Td_C'] = (237.3 * alpha) / (17.27 - alpha)
    
#     return df

# # ==========================================
# # PARALLEL WORKER FUNCTION
# # ==========================================
# def process_station_bias(worker_payload):
#     stn_name, stn_file, stn_json_data = worker_payload
#     state = stn_name.split('_')[0]
    
#     # 1. LOAD OBSERVATIONS 
#     df_stn = pd.read_csv(stn_file)
#     df_stn = df_stn.rename(columns={'temperature': 'T_C', 'relative_humidity': 'RH_obs'})
#     df_stn['T_C'] = pd.to_numeric(df_stn['T_C'], errors='coerce')
#     df_stn['RH_obs'] = pd.to_numeric(df_stn['RH_obs'], errors='coerce')
#     df_stn['datetime'] = pd.to_datetime(df_stn['datetime'], errors='coerce').dt.tz_localize(None).dt.round('h')
    
#     # Clean Extremes
#     ext_mask = (df_stn['T_C'] < -40) | (df_stn['T_C'] > 120) | (df_stn['RH_obs'] < 0) | (df_stn['RH_obs'] > 100)
#     df_stn.loc[ext_mask, ['T_C', 'RH_obs']] = np.nan
#     df_stn = df_stn.set_index('datetime').dropna(subset=['T_C', 'RH_obs'])
#     df_stn = calc_psychrometrics(df_stn, source='station')
    
#     # 2. PARSE NLDAS JSON
#     records = []
#     for ym, days in stn_json_data.items():
#         for date_str, data_dict in days.items():
#             base_dt = pd.to_datetime(date_str, format="%Y%m%d")
#             has_psurf = 'psurf' in data_dict
#             for h in range(len(data_dict['tair'])):
#                 rec = {
#                     'datetime': base_dt + pd.Timedelta(hours=h), 
#                     'Tair': data_dict['tair'][h], 
#                     'Qair': data_dict['qair'][h]
#                 }
#                 if has_psurf: rec['Psurf'] = data_dict['psurf'][h]
#                 records.append(rec)
                
#     if not records: return None, None
        
#     df_nldas = pd.DataFrame(records).set_index('datetime')
#     df_nldas['T_C'] = df_nldas['Tair'] - 273.15 if df_nldas['Tair'].mean() > 200 else df_nldas['Tair']
#     df_nldas['Q_kg_kg'] = df_nldas['Qair']
#     if 'Psurf' in df_nldas.columns:
#         df_nldas['P_hPa'] = df_nldas['Psurf'] / 100.0  
        
#     df_nldas = calc_psychrometrics(df_nldas, source='nldas')
    
#     # 3. MERGE & CALCULATE BIAS (NLDAS Sim - Station Obs)
#     merged = df_stn[['T_C', 'Td_C', 'Enthalpy_kJ_kg']].join(
#         df_nldas[['T_C', 'Td_C', 'Enthalpy_kJ_kg']], lsuffix='_obs', rsuffix='_sim', how='inner'
#     )
    
#     # Calculate Biases
#     merged['Bias_T_C'] = merged['T_C_sim'] - merged['T_C_obs']
#     merged['Bias_Td_C'] = merged['Td_C_sim'] - merged['Td_C_obs']
#     merged['Bias_Enthalpy'] = merged['Enthalpy_kJ_kg_sim'] - merged['Enthalpy_kJ_kg_obs']
    
#     # Group by Year
#     merged['Year'] = merged.index.year
#     yearly_bias = merged.groupby('Year')[['Bias_T_C', 'Bias_Td_C', 'Bias_Enthalpy']].mean().reset_index()
#     yearly_bias.insert(0, 'State', state)
#     yearly_bias.insert(0, 'Station', stn_name)
    
#     # Group by Month-Year for plotting
#     merged['Month_Year'] = merged.index.to_period('M')
#     monthly_bias = merged.groupby('Month_Year')[['Bias_T_C', 'Bias_Td_C', 'Bias_Enthalpy']].mean().reset_index()
#     monthly_bias.insert(0, 'State', state)
#     monthly_bias.insert(0, 'Station', stn_name)
#     monthly_bias['Month_Year'] = monthly_bias['Month_Year'].dt.to_timestamp() # convert back for plotting
    
#     return yearly_bias, monthly_bias

# # ==========================================
# # MAIN EXECUTION
# # ==========================================
# if __name__ == '__main__':
#     print(f"Loading JSON datasets...")
    
#     all_nldas_data = {}
#     json_files = glob.glob(os.path.join(JSON_DATA_DIR, '*_extracted.json'))
    
#     for jf_path in json_files:
#         with open(jf_path, 'r') as jf:
#             year_data = json.load(jf)
#             for stn, stn_data in year_data.items():
#                 state = stn.split('_')[0]
#                 if state in TARGET_STATES:  # ONLY KEEP TX AND VA
#                     if stn not in all_nldas_data:
#                         all_nldas_data[stn] = {}
#                     all_nldas_data[stn].update(stn_data)

#     print(f"Filtered to {len(all_nldas_data)} stations in {TARGET_STATES}.")

#     station_payloads = []
#     for stn_name in all_nldas_data.keys():
#         stn_file = os.path.join(STATION_DIR, f"{stn_name}.csv")
#         if os.path.exists(stn_file):
#             station_payloads.append((stn_name, stn_file, all_nldas_data[stn_name]))

#     all_yearly_bias = []
#     all_monthly_bias = []

#     max_cores = min(multiprocessing.cpu_count(), len(station_payloads), 32)
#     print(f"\n*** Starting Parallel Processing on {max_cores} Cores ***")
    
#     with ProcessPoolExecutor(max_workers=max_cores) as executor:
#         futures = [executor.submit(process_station_bias, payload) for payload in station_payloads]
#         for i, future in enumerate(as_completed(futures)):
#             yearly_df, monthly_df = future.result()
            
#             if yearly_df is not None:
#                 all_yearly_bias.append(yearly_df)
#                 all_monthly_bias.append(monthly_df)
                
#             print(f"Processed {i+1}/{len(station_payloads)}", end='\r')

#     # ==========================================
#     # AGGREGATE AND SAVE
#     # ==========================================
#     print("\n\nAggregating results...")
    
#     if not all_yearly_bias:
#         print("No data processed. Exiting.")
#         exit()

#     df_year_master = pd.concat(all_yearly_bias, ignore_index=True)
#     df_month_master = pd.concat(all_monthly_bias, ignore_index=True)
    
#     # Export the CSV Neelam requested
#     csv_path = os.path.join(OUTPUT_DIR, "TX_VA_Yearly_Bias_Summary.csv")
#     df_year_master.to_csv(csv_path, index=False)
#     print(f"Saved Yearly CSV to: {csv_path}")
    
#     # ==========================================
#     # PLOT TIMESERIES TO PROVE THE 2014-2015 JUMP
#     # ==========================================
#     print("Generating Monthly Bias Plot...")
    
#     variables = [
#         ('Bias_T_C', 'Dry-Bulb Temp Bias (°C)'),
#         ('Bias_Td_C', 'Dew Point Bias (°C)'),
#         ('Bias_Enthalpy', 'Enthalpy Bias (kJ/kg)')
#     ]
    
#     fig, axes = plt.subplots(3, 1, figsize=(16, 14), sharex=True)
#     fig.suptitle("NLDAS-3 vs USCRN Bias Over Time (Texas and Virginia)", fontsize=20, fontweight='bold')
    
#     colors = {'TX': 'tab:blue', 'VA': 'tab:orange'}
    
#     for ax, (var_col, title) in zip(axes, variables):
#         ax.set_title(title, fontweight='bold')
#         ax.axhline(0, color='black', linewidth=1, linestyle='-')
        
#         # Add the 2015 Breakline
#         ax.axvline(pd.to_datetime('2015-01-01'), color='red', linestyle='--', linewidth=2, label='Proposed 2015 Breakpoint')
        
#         for state in TARGET_STATES:
#             state_data = df_month_master[df_month_master['State'] == state]
            
#             # Plot individual stations thin and transparent
#             for stn in state_data['Station'].unique():
#                 stn_data = state_data[state_data['Station'] == stn].sort_values('Month_Year')
#                 ax.plot(stn_data['Month_Year'], stn_data[var_col], color=colors[state], alpha=0.15, linewidth=1)
                
#             # Plot the State Mean thick and opaque
#             state_mean = state_data.groupby('Month_Year')[var_col].mean().reset_index()
#             ax.plot(state_mean['Month_Year'], state_mean[var_col], color=colors[state], alpha=0.9, linewidth=3, label=f'{state} Mean')
            
#         ax.set_ylabel("Bias (NLDAS - Obs)")
#         ax.grid(True, alpha=0.3)
#         if ax == axes[0]:  # Only put legend on the top plot
#             ax.legend(loc='upper left', bbox_to_anchor=(1.01, 1))
            
#     plt.xlabel("Date")
#     plt.tight_layout()
#     plot_path = os.path.join(OUTPUT_DIR, "TX_VA_Monthly_Bias_Timeseries.png")
#     fig.savefig(plot_path, dpi=300, bbox_inches='tight')
#     print(f"Saved Plot to: {plot_path}")
#     print("Done!")

'''

it was too aggregated so it was hard to know if it was isolated to certain stations or not 


'''


import os
import glob
import json
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg') # CRITICAL for parallel plotting on HPCs
import matplotlib.pyplot as plt
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing

# Plotting configuration
plt.rcParams.update({'font.size': 12})
warnings.filterwarnings('ignore')

# ==========================================
# CONFIGURATION
# ==========================================
JSON_DATA_DIR = './nldas_station_reports_sequential/yearly_checkpoints_ALL'
STATION_DIR = '/discover/nobackup/cmbreen/datacenters/uscrn_independent_data'
OUTPUT_DIR = './nldas_break_investigation'

SCATTER_DIR = os.path.join(OUTPUT_DIR, 'scatter_plots')
TABLE_DIR = os.path.join(OUTPUT_DIR, 'station_tables')

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(SCATTER_DIR, exist_ok=True)
os.makedirs(TABLE_DIR, exist_ok=True)

TARGET_STATES = ['TX', 'VA']
TARGET_YEARS = [2006, 2007, 2008, 2009, 2010]

# ==========================================
# HELPER FUNCTIONS
# ==========================================
def calc_psychrometrics(df, source='station'):
    """Calculates psychrometrics, including Dew Point (Td_C)."""
    e_s = 6.112 * np.exp((17.67 * df['T_C']) / (df['T_C'] + 243.5))
    
    if source == 'nldas':
        p_hpa = df['P_hPa'] if 'P_hPa' in df.columns else 1013.25
        e = (df['Q_kg_kg'] * p_hpa) / (0.622 + 0.378 * df['Q_kg_kg'])
        df['RH_derived'] = np.clip(100.0 * (e / e_s), 0, 100)
        df['RH_used'] = df['RH_derived']
        
    elif source == 'station':
        p_hpa = 1013.25  
        e = e_s * (df['RH_obs'] / 100.0)
        df['Q_derived'] = (0.622 * e) / (p_hpa - 0.378 * e)
        df['Q_kg_kg'] = df['Q_derived'] 
        df['RH_used'] = df['RH_obs']
        
    df['Enthalpy_kJ_kg'] = 1.006 * df['T_C'] + df['Q_kg_kg'] * (2501 + 1.86 * df['T_C'])
    
    rh_safe = np.clip(df['RH_used'], 0.1, 100.0)
    alpha = np.log(rh_safe / 100.0) + (17.27 * df['T_C']) / (237.3 + df['T_C'])
    df['Td_C'] = (237.3 * alpha) / (17.27 - alpha)
    
    return df

# ==========================================
# PARALLEL WORKER FUNCTION
# ==========================================
def process_station_bias(worker_payload):
    stn_name, stn_file, stn_json_data = worker_payload
    state = stn_name.split('_')[0]
    
    # 1. LOAD OBSERVATIONS 
    df_stn = pd.read_csv(stn_file)
    df_stn = df_stn.rename(columns={'temperature': 'T_C', 'relative_humidity': 'RH_obs'})
    df_stn['T_C'] = pd.to_numeric(df_stn['T_C'], errors='coerce')
    df_stn['RH_obs'] = pd.to_numeric(df_stn['RH_obs'], errors='coerce')
    df_stn['datetime'] = pd.to_datetime(df_stn['datetime'], errors='coerce').dt.tz_localize(None).dt.round('h')
    
    ext_mask = (df_stn['T_C'] < -40) | (df_stn['T_C'] > 120) | (df_stn['RH_obs'] < 0) | (df_stn['RH_obs'] > 100)
    df_stn.loc[ext_mask, ['T_C', 'RH_obs']] = np.nan
    df_stn = df_stn.set_index('datetime').dropna(subset=['T_C', 'RH_obs'])
    df_stn = calc_psychrometrics(df_stn, source='station')
    
    # 2. PARSE NLDAS JSON
    records = []
    for ym, days in stn_json_data.items():
        for date_str, data_dict in days.items():
            base_dt = pd.to_datetime(date_str, format="%Y%m%d")
            has_psurf = 'psurf' in data_dict
            for h in range(len(data_dict['tair'])):
                rec = {
                    'datetime': base_dt + pd.Timedelta(hours=h), 
                    'Tair': data_dict['tair'][h], 
                    'Qair': data_dict['qair'][h]
                }
                if has_psurf: rec['Psurf'] = data_dict['psurf'][h]
                records.append(rec)
                
    if not records: return None, None
        
    df_nldas = pd.DataFrame(records).set_index('datetime')
    df_nldas['T_C'] = df_nldas['Tair'] - 273.15 if df_nldas['Tair'].mean() > 200 else df_nldas['Tair']
    df_nldas['Q_kg_kg'] = df_nldas['Qair']
    if 'Psurf' in df_nldas.columns:
        df_nldas['P_hPa'] = df_nldas['Psurf'] / 100.0  
        
    df_nldas = calc_psychrometrics(df_nldas, source='nldas')
    
    # 3. MERGE & CALCULATE BIAS
    merged = df_stn[['T_C', 'RH_used', 'Td_C', 'Enthalpy_kJ_kg']].join(
        df_nldas[['T_C', 'RH_used', 'Td_C', 'Enthalpy_kJ_kg']], lsuffix='_obs', rsuffix='_sim', how='inner'
    )
    
    merged['Bias_T_C'] = merged['T_C_sim'] - merged['T_C_obs']
    merged['Bias_RH'] = merged['RH_used_sim'] - merged['RH_used_obs']
    merged['Bias_Td_C'] = merged['Td_C_sim'] - merged['Td_C_obs']
    merged['Bias_Enthalpy'] = merged['Enthalpy_kJ_kg_sim'] - merged['Enthalpy_kJ_kg_obs']
    
    merged['Year'] = merged.index.year
    merged['Month'] = merged.index.month

    # ---------------------------------------------------------
    # NEW: Generate Scatter Plots for 2006-2010 (2x3 Grids)
    # ---------------------------------------------------------
    merged_target_yrs = merged[merged['Year'].isin(TARGET_YEARS)]
    
    if not merged_target_yrs.empty:
        # A. Save Monthly Bias Tables for this Station (2006-2010)
        stn_monthly = merged_target_yrs.groupby(['Year', 'Month'])[['Bias_T_C', 'Bias_RH', 'Bias_Td_C', 'Bias_Enthalpy']].mean().reset_index()
        stn_monthly.to_csv(os.path.join(TABLE_DIR, f"{stn_name}_monthly_bias_2006_2010.csv"), index=False)
        
        # B. Plot 2x3 Scatters for each Variable
        plot_vars = [
            ('T_C', 'Temperature (°C)'),
            ('RH_used', 'Relative Humidity (%)'),
            ('Td_C', 'Dew Point (°C)'),
            ('Enthalpy_kJ_kg', 'Enthalpy (kJ/kg)')
        ]
        
        for var_prefix, var_name in plot_vars:
            fig, axes = plt.subplots(2, 3, figsize=(15, 10))
            fig.suptitle(f"{stn_name} - {var_name} (Sim vs Obs)", fontsize=16, fontweight='bold')
            axes = axes.flatten()
            
            for i, yr in enumerate(TARGET_YEARS):
                ax = axes[i]
                df_yr = merged_target_yrs[merged_target_yrs['Year'] == yr]
                
                if not df_yr.empty:
                    obs = df_yr[f"{var_prefix}_obs"]
                    sim = df_yr[f"{var_prefix}_sim"]
                    
                    # Scatter plot with low alpha since there are ~8760 points per year
                    ax.scatter(obs, sim, alpha=0.15, s=8, color='tab:blue')
                    
                    # Add 1:1 Line
                    min_val = min(obs.min(), sim.min())
                    max_val = max(obs.max(), sim.max())
                    ax.plot([min_val, max_val], [min_val, max_val], 'r--', lw=2, label='1:1 Line')
                    
                    ax.set_title(f"Year: {yr}", fontweight='bold')
                    ax.set_xlabel("Station Observed")
                    ax.set_ylabel("NLDAS Simulated")
                    ax.grid(True, alpha=0.3)
                else:
                    ax.set_title(f"Year: {yr} (No Data)")
                    ax.axis('off')
            
            # Hide the 6th subplot (bottom right) since we only have 5 years
            axes[-1].axis('off')
            plt.tight_layout()
            
            # Save and strictly close to prevent memory leaks
            fig.savefig(os.path.join(SCATTER_DIR, f"{stn_name}_{var_prefix}_scatter.png"), dpi=150, bbox_inches='tight')
            plt.close(fig)

    # ---------------------------------------------------------
    # ORIGINAL: Yearly and Monthly TimeSeries outputs
    # ---------------------------------------------------------
    yearly_bias = merged.groupby('Year')[['Bias_T_C', 'Bias_RH', 'Bias_Td_C', 'Bias_Enthalpy']].mean().reset_index()
    yearly_bias.insert(0, 'State', state)
    yearly_bias.insert(0, 'Station', stn_name)
    
    merged['Month_Year'] = merged.index.to_period('M')
    monthly_bias = merged.groupby('Month_Year')[['Bias_T_C', 'Bias_RH', 'Bias_Td_C', 'Bias_Enthalpy']].mean().reset_index()
    monthly_bias.insert(0, 'State', state)
    monthly_bias.insert(0, 'Station', stn_name)
    monthly_bias['Month_Year'] = monthly_bias['Month_Year'].dt.to_timestamp() 
    
    return yearly_bias, monthly_bias

# ==========================================
# MAIN EXECUTION
# ==========================================
if __name__ == '__main__':
    print(f"Loading JSON datasets...")
    
    all_nldas_data = {}
    json_files = glob.glob(os.path.join(JSON_DATA_DIR, '*_extracted.json'))
    
    for jf_path in json_files:
        with open(jf_path, 'r') as jf:
            year_data = json.load(jf)
            for stn, stn_data in year_data.items():
                state = stn.split('_')[0]
                if state in TARGET_STATES:  
                    if stn not in all_nldas_data:
                        all_nldas_data[stn] = {}
                    all_nldas_data[stn].update(stn_data)

    print(f"Filtered to {len(all_nldas_data)} stations in {TARGET_STATES}.")

    station_payloads = []
    for stn_name in all_nldas_data.keys():
        stn_file = os.path.join(STATION_DIR, f"{stn_name}.csv")
        if os.path.exists(stn_file):
            station_payloads.append((stn_name, stn_file, all_nldas_data[stn_name]))

    all_yearly_bias = []
    all_monthly_bias = []

    max_cores = min(multiprocessing.cpu_count(), len(station_payloads), 32)
    print(f"\n*** Starting Parallel Processing on {max_cores} Cores ***")
    
    with ProcessPoolExecutor(max_workers=max_cores) as executor:
        futures = [executor.submit(process_station_bias, payload) for payload in station_payloads]
        for i, future in enumerate(as_completed(futures)):
            yearly_df, monthly_df = future.result()
            
            if yearly_df is not None:
                all_yearly_bias.append(yearly_df)
                all_monthly_bias.append(monthly_df)
                
            print(f"Processed {i+1}/{len(station_payloads)}", end='\r')

    # ==========================================
    # AGGREGATE AND SAVE
    # ==========================================
    print("\n\nAggregating results...")
    
    if not all_yearly_bias:
        print("No data processed. Exiting.")
        exit()

    df_year_master = pd.concat(all_yearly_bias, ignore_index=True)
    df_month_master = pd.concat(all_monthly_bias, ignore_index=True)
    
    # ---------------------------------------------------------
    # NEW: Overall Summary Table for 2006-2010
    # ---------------------------------------------------------
    print("\n===========================================================")
    print(" OVERALL BIAS SUMMARY TABLE (2006 - 2010)")
    print("===========================================================")
    overall_summary = df_year_master[df_year_master['Year'].isin(TARGET_YEARS)]
    overall_summary_table = overall_summary.groupby('Year')[['Bias_T_C', 'Bias_RH', 'Bias_Td_C', 'Bias_Enthalpy']].mean().round(3)
    print(overall_summary_table.to_string())
    print("===========================================================\n")
    
    # Save the summary table to CSV
    summary_path = os.path.join(OUTPUT_DIR, "Overall_Bias_Summary_2006_2010.csv")
    overall_summary_table.to_csv(summary_path)
    
    csv_path = os.path.join(OUTPUT_DIR, "TX_VA_Yearly_Bias_Summary_ALL.csv")
    df_year_master.to_csv(csv_path, index=False)
    print(f"Saved Full Yearly CSV to: {csv_path}")
    
    # ==========================================
    # PLOT TIMESERIES
    # ==========================================
    print("Generating Monthly Bias Plot...")
    
    variables = [
        ('Bias_T_C', 'Dry-Bulb Temp Bias (°C)'),
        ('Bias_Td_C', 'Dew Point Bias (°C)'),
        ('Bias_Enthalpy', 'Enthalpy Bias (kJ/kg)')
    ]
    
    fig, axes = plt.subplots(3, 1, figsize=(16, 14), sharex=True)
    fig.suptitle("NLDAS-3 vs USCRN Bias Over Time (Texas and Virginia)", fontsize=20, fontweight='bold')
    
    colors = {'TX': 'tab:blue', 'VA': 'tab:orange'}
    
    for ax, (var_col, title) in zip(axes, variables):
        ax.set_title(title, fontweight='bold')
        ax.axhline(0, color='black', linewidth=1, linestyle='-')
        ax.axvline(pd.to_datetime('2015-01-01'), color='red', linestyle='--', linewidth=2, label='Proposed 2015 Breakpoint')
        
        for state in TARGET_STATES:
            state_data = df_month_master[df_month_master['State'] == state]
            
            for stn in state_data['Station'].unique():
                stn_data = state_data[state_data['Station'] == stn].sort_values('Month_Year')
                ax.plot(stn_data['Month_Year'], stn_data[var_col], color=colors[state], alpha=0.15, linewidth=1)
                
            state_mean = state_data.groupby('Month_Year')[var_col].mean().reset_index()
            ax.plot(state_mean['Month_Year'], state_mean[var_col], color=colors[state], alpha=0.9, linewidth=3, label=f'{state} Mean')
            
        ax.set_ylabel("Bias (NLDAS - Obs)")
        ax.grid(True, alpha=0.3)
        if ax == axes[0]:  
            ax.legend(loc='upper left', bbox_to_anchor=(1.01, 1))
            
    plt.xlabel("Date")
    plt.tight_layout()
    plot_path = os.path.join(OUTPUT_DIR, "TX_VA_Monthly_Bias_Timeseries.png")
    fig.savefig(plot_path, dpi=300, bbox_inches='tight')
    print(f"Saved Plot to: {plot_path}")
    print("Done!")