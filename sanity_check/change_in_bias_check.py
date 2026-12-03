'''
should make a nice little dot plot
'''
import os
import glob
import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import warnings
from sklearn.metrics import mean_squared_error
import multiprocessing
from concurrent.futures import ProcessPoolExecutor, as_completed

# Plotting configuration
plt.rcParams.update({'font.size': 12})
warnings.filterwarnings('ignore')

# ==========================================
# CONFIGURATION
# ==========================================
JSON_DATA_DIR = './nldas_station_reports_sequential/yearly_checkpoints_ALL'
STATION_DIR = '/discover/nobackup/cmbreen/datacenters/uscrn_independent_data'
OUTPUT_DIR = './nldas_break_investigation'

TARGET_STATES = ['TX', 'VA']
START_YEAR = 2002
END_YEAR = 2023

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
def process_station_rmse(worker_payload):
    stn_name, stn_file, stn_json_data = worker_payload
    
    # 1. LOAD OBSERVATIONS 
    df_stn = pd.read_csv(stn_file, usecols=['datetime', 'temperature', 'relative_humidity'])
    df_stn = df_stn.rename(columns={'temperature': 'T_C', 'relative_humidity': 'RH_obs'})
    df_stn['datetime'] = pd.to_datetime(df_stn['datetime'], errors='coerce').dt.tz_localize(None).dt.round('h')
    df_stn['Year'] = df_stn['datetime'].dt.year
    
    # --- CHECK DROP CRITERIA BEFORE FILTERING EXTREMES ---
    drop_years = set()
    for yr, group in df_stn.groupby('Year'):
        valid_rh = pd.to_numeric(group['RH_obs'], errors='coerce').dropna()
        valid_t = pd.to_numeric(group['T_C'], errors='coerce').dropna()
        
        bad_rh_pct = (valid_rh <= 0).mean() * 100 if len(valid_rh) > 0 else 0
        bad_t_pct = (valid_t == 0.0).mean() * 100 if len(valid_t) > 0 else 0
        
        if bad_rh_pct > 75 or bad_t_pct == 100:
            drop_years.add(yr)
            
    # --- FILTER EXTREMES & PREP FOR MERGE ---
    df_stn['T_C'] = pd.to_numeric(df_stn['T_C'], errors='coerce')
    df_stn['RH_obs'] = pd.to_numeric(df_stn['RH_obs'], errors='coerce')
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
                
    if not records: return []
        
    df_nldas = pd.DataFrame(records).set_index('datetime')
    df_nldas['T_C'] = df_nldas['Tair'] - 273.15 if df_nldas['Tair'].mean() > 200 else df_nldas['Tair']
    df_nldas['Q_kg_kg'] = df_nldas['Qair']
    if 'Psurf' in df_nldas.columns:
        df_nldas['P_hPa'] = df_nldas['Psurf'] / 100.0  
        
    df_nldas = calc_psychrometrics(df_nldas, source='nldas')
    
    # 3. MERGE & CALCULATE RMSE PER YEAR
    merged = df_stn[['RH_used']].join(df_nldas[['RH_used']], lsuffix='_obs', rsuffix='_sim', how='inner')
    merged['Year'] = merged.index.year
    
    results = []
    # Guarantee we check years from START_YEAR to END_YEAR based on raw data presence
    years_to_process = set(merged['Year'].unique()).union(drop_years)
    
    for yr in years_to_process:
        if yr < START_YEAR or yr > END_YEAR: continue
            
        group = merged[merged['Year'] == yr]
        clean = group.dropna(subset=['RH_used_obs', 'RH_used_sim'])
        
        is_dropped = yr in drop_years
        
        if len(clean) > 50: # Require at least 50 valid hours to calculate a meaningful RMSE
            rmse = np.sqrt(mean_squared_error(clean['RH_used_obs'], clean['RH_used_sim']))
        else:
            # If the year was dropped and no valid data exists, we give it a placeholder high RMSE 
            # so it plots as dark red with the thick black outline. 
            rmse = 30.0 if is_dropped else np.nan
            
        if not np.isnan(rmse):
            results.append({
                'Station': stn_name,
                'Year': yr,
                'RH_RMSE': rmse,
                'Is_Dropped': is_dropped
            })
            
    return results

# # ==========================================
# # MAIN EXECUTION
# # ==========================================
# if __name__ == '__main__':
#     print(f"Loading JSON datasets from {JSON_DATA_DIR}...")
    
#     all_nldas_data = {}
#     json_files = glob.glob(os.path.join(JSON_DATA_DIR, '*_extracted.json'))
    
#     for jf_path in json_files:
#         with open(jf_path, 'r') as jf:
#             year_data = json.load(jf)
#             for stn, stn_data in year_data.items():
#                 state = stn.split('_')[0]
#                 if state in TARGET_STATES:  
#                     if stn not in all_nldas_data:
#                         all_nldas_data[stn] = {}
#                     all_nldas_data[stn].update(stn_data)

#     print(f"Loaded {len(all_nldas_data)} target stations. Initiating Parallel Processing...")

#     station_payloads = []
#     for stn_name in all_nldas_data.keys():
#         if 'combined' in stn_name.lower() or 'all_' in stn_name.lower():
#             continue
            
#         stn_file = os.path.join(STATION_DIR, f"{stn_name}.csv")
#         if os.path.exists(stn_file):
#             station_payloads.append((stn_name, stn_file, all_nldas_data[stn_name]))

#     all_data = []
#     max_cores = min(multiprocessing.cpu_count(), len(station_payloads), 32)
    
#     with ProcessPoolExecutor(max_workers=max_cores) as executor:
#         futures = [executor.submit(process_station_rmse, payload) for payload in station_payloads]
#         for i, future in enumerate(as_completed(futures)):
#             result_list = future.result()
#             all_data.extend(result_list)
#             print(f"Processed {i+1}/{len(station_payloads)}", end='\r')

#     print("\n\nGenerating RMSE Plot...")
    
#     df_all = pd.DataFrame(all_data)
    
#     if df_all.empty:
#         print("No valid data found to plot!")
#     else:
#         # ==========================================
#         # PREPARE X-AXIS MAPPING
#         # ==========================================
#         all_stations = sorted(list(df_all['Station'].unique()))
#         station_to_x = {stn: i for i, stn in enumerate(all_stations)}
#         df_all['x_coord'] = df_all['Station'].map(station_to_x)
        
#         # Split data for styling
#         df_kept = df_all[~df_all['Is_Dropped']]
#         df_dropped = df_all[df_all['Is_Dropped']]

#         # Define color scale limits for RMSE
#         # Generally, an RMSE of 20+ for RH is quite poor.
#         VMAX_RMSE = 20.0 

#         plt.figure(figsize=(16, 8))

#         # 1. Plot KEPT years (Thin gray outline)
#         if not df_kept.empty:
#             sc = plt.scatter(
#                 df_kept['x_coord'], df_kept['Year'], 
#                 c=df_kept['RH_RMSE'], cmap='Reds',      
#                 s=100, edgecolor='gray', linewidth=0.5,
#                 alpha=0.9, vmin=0, vmax=VMAX_RMSE 
#             )
            
#         # 2. Plot DROPPED years (Thick black outline, slightly larger)
#         if not df_dropped.empty:
#             sc_drop = plt.scatter(
#                 df_dropped['x_coord'], df_dropped['Year'], 
#                 c=df_dropped['RH_RMSE'], cmap='Reds',      
#                 s=150, edgecolor='black', linewidth=3, # THICK OUTLINE
#                 alpha=1.0, vmin=0, vmax=VMAX_RMSE 
#             )

#         # Add colorbar
#         plt.colorbar(sc, label='Avg Relative Humidity RMSE (%)')

#         plt.title('Texas & Virginia: Relative Humidity RMSE by Year (NLDAS3 vs Obs)\nThick Black Outline = Year Failed QAQC Drop Criteria', fontsize=16, fontweight='bold')
#         plt.xlabel('Datacenter / Station', fontsize=14)
#         plt.ylabel('Year', fontsize=14)

#         # Format Axes
#         plt.xticks(ticks=range(len(all_stations)), labels=all_stations, rotation=45, ha='right', fontsize=10)
#         plt.xlim(-1, len(all_stations))
#         plt.yticks(np.arange(START_YEAR, END_YEAR + 1, 1))
#         plt.ylim(START_YEAR - 0.5, END_YEAR + 0.5)

#         # Gridlines
#         plt.grid(axis='y', linestyle='-', alpha=0.3)
#         plt.grid(axis='x', linestyle='--', alpha=0.1)

#         plt.tight_layout()
#         #
#         #plt.show()
#         os.makedirs(OUTPUT_DIR, exist_ok=True)
#         plot_path = os.path.join(OUTPUT_DIR, "TX_VA_Yearly_Bias_Scatter.png")
#         plt.savefig(plot_path, dpi=300, bbox_inches='tight')
#         print(f"Saved Plot to: {plot_path}")


# ==========================================
# MAIN EXECUTION
# ==========================================
if __name__ == '__main__':
    print(f"Loading JSON datasets from {JSON_DATA_DIR}...")
    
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

    print(f"Loaded {len(all_nldas_data)} target stations. Initiating Parallel Processing...")

    station_payloads = []
    for stn_name in all_nldas_data.keys():
        if 'combined' in stn_name.lower() or 'all_' in stn_name.lower():
            continue
            
        # FIXED: Using glob to handle the "_USCRN_hourly.csv" suffix
        search_pattern = os.path.join(STATION_DIR, f"{stn_name}*.csv")
        matching_files = glob.glob(search_pattern)
        
        if matching_files:
            stn_file = matching_files[0]
            station_payloads.append((stn_name, stn_file, all_nldas_data[stn_name]))
        else:
            print(f"WARNING: Could not find CSV matching: {search_pattern}")

    # FIXED: Added safety check
    if len(station_payloads) == 0:
        print(f"\nCRITICAL: No station CSV files found in {STATION_DIR}!")
        print("Exiting to prevent crash...")
        exit()

    all_data = []
    # FIXED: Added max(1, ...) to prevent max_workers=0 error
    max_cores = max(1, min(multiprocessing.cpu_count(), len(station_payloads), 32))
    
    with ProcessPoolExecutor(max_workers=max_cores) as executor:
        futures = [executor.submit(process_station_rmse, payload) for payload in station_payloads]
        for i, future in enumerate(as_completed(futures)):
            result_list = future.result()
            all_data.extend(result_list)
            print(f"Processed {i+1}/{len(station_payloads)}", end='\r')

    print("\n\nGenerating RMSE Plot...")
    
    df_all = pd.DataFrame(all_data)
    
    if df_all.empty:
        print("No valid data found to plot!")
    else:
        # ==========================================
        # PREPARE X-AXIS MAPPING
        # ==========================================
        all_stations = sorted(list(df_all['Station'].unique()))
        station_to_x = {stn: i for i, stn in enumerate(all_stations)}
        df_all['x_coord'] = df_all['Station'].map(station_to_x)
        
        # Split data for styling
        df_kept = df_all[~df_all['Is_Dropped']]
        df_dropped = df_all[df_all['Is_Dropped']]

        # Define color scale limits for RMSE
        VMAX_RMSE = 20.0 

        plt.figure(figsize=(16, 8))

        sc = None  # Setup a placeholder for colorbar safety

        # 1. Plot KEPT years (Thin gray outline)
        if not df_kept.empty:
            sc = plt.scatter(
                df_kept['x_coord'], df_kept['Year'], 
                c=df_kept['RH_RMSE'], cmap='Reds',      
                s=100, edgecolor='gray', linewidth=0.5,
                alpha=0.9, vmin=0, vmax=VMAX_RMSE 
            )
            
        # 2. Plot DROPPED years (Thick black outline, slightly larger)
        if not df_dropped.empty:
            sc_drop = plt.scatter(
                df_dropped['x_coord'], df_dropped['Year'], 
                c=df_dropped['RH_RMSE'], cmap='Reds',      
                s=150, edgecolor='black', linewidth=3, # THICK OUTLINE
                alpha=1.0, vmin=0, vmax=VMAX_RMSE 
            )
            # If df_kept was empty, we need to use sc_drop for the colorbar
            if sc is None:
                sc = sc_drop

        # Add colorbar
        if sc is not None:
            plt.colorbar(sc, label='Avg Relative Humidity RMSE (%)')

        plt.title('Texas & Virginia: Relative Humidity RMSE by Year (NLDAS3 vs Obs)\nThick Black Outline = Year Failed QAQC Drop Criteria', fontsize=16, fontweight='bold')
        plt.xlabel('Datacenter / Station', fontsize=14)
        plt.ylabel('Year', fontsize=14)

        # Format Axes
        plt.xticks(ticks=range(len(all_stations)), labels=all_stations, rotation=45, ha='right', fontsize=10)
        plt.xlim(-1, len(all_stations))
        plt.yticks(np.arange(START_YEAR, END_YEAR + 1, 1))
        plt.ylim(START_YEAR - 0.5, END_YEAR + 0.5)

        # Gridlines
        plt.grid(axis='y', linestyle='-', alpha=0.3)
        plt.grid(axis='x', linestyle='--', alpha=0.1)

        plt.tight_layout()
        
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        plot_path = os.path.join(OUTPUT_DIR, "TX_VA_Yearly_Bias_Scatter.png")
        plt.savefig(plot_path, dpi=300, bbox_inches='tight')
        print(f"Saved Plot to: {plot_path}")









