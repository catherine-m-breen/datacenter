'''

We are going to mimic the format for the USCRN pulls; aka using JSON format, 
because that did seem to work okay and the 15 x 15 km is not working (we will still let that run just to see) 

'''

'''
NLDAS-3 Nearest-Point Extraction (Direct to JSON)

- Finds the nearest lat/lon point for each Datacenter ID
- Batches by month and workers write directly to JSON files to prevent IPC freezing
- Generates JSONs structured for easy parsing:
  { datacenter_id : { YYYYMM : { YYYYMMDD : { 'tair': [], 'qair': [], 'psurf': [] } } } }
'''
'''
NLDAS-3 Nearest-Point Extraction (Direct to JSON)

- Organizes outputs cleanly into: JSON_VERSION / State / Datacenter_ID / {YYYYMM}_extracted.json
- Finds the nearest lat/lon point for each Datacenter ID
- Batches by month to minimize NetCDF reads
- JSONs structured for easy parsing downstream (identical to USCRN flow)
'''
'''
NLDAS-3 Nearest-Point Extraction (Direct to JSON)

- Target Variables: Tair, Qair, PSurf, Rainf, Wind_N, Wind_E
- Organizes cleanly into: JSON_VERSION / State / {DatacenterID}_allyears.json
- Batches by month in parallel to avoid freezing, then auto-assembles at the end.
- Set up for a 1-year Virginia test.
'''

'''
intermediate saving
'''

import os
import glob
import json
import numpy as np
import pandas as pd
import xarray as xr
import netCDF4 as nc
import warnings
from multiprocessing import Pool, cpu_count
from collections import defaultdict

warnings.filterwarnings('ignore')

# ==========================================
# CONFIGURATION
# ==========================================
NLDAS_DIR = '/discover/nobackup/projects/eis_nldas3/DATA/forcing/hourly'
DATACENTER_DIR = '/discover/nobackup/cmbreen/datacenters/uscrn_independent_data'
OUTPUT_DIR = './nldas_station_reports_sequential'
INTERMEDIATE_DIR = os.path.join(OUTPUT_DIR, 'yearly_checkpoints_ALLUSCRNdata')

PRIORITY_STATES = ['TX', 'IL', 'OH', 'VA', 'IA', 'NC', 'NM', 'NE']
prioritize = False 

if prioritize:
    FINAL_JSON = os.path.join(OUTPUT_DIR, 'PRIORITY_STATIONS_NLDAS.json')
else:
    FINAL_JSON = os.path.join(OUTPUT_DIR, 'ALL_STATIONS_NLDAS.json')

os.makedirs(INTERMEDIATE_DIR, exist_ok=True)

NLDAS_TMP = 'Tair'      
NLDAS_SPFH = 'Qair'    
NLDAS_PSURF = 'PSurf'

slurm_cpus = os.environ.get('SLURM_CPUS_PER_TASK')
if slurm_cpus:
    NUM_WORKERS = int(slurm_cpus)
else:
    NUM_WORKERS = max(1, cpu_count() - 2)

# ==========================================
# 1. GATHER STATION COORDINATES
# ==========================================
all_station_files = [f for f in glob.glob(os.path.join(STATION_DIR, '*.csv')) if not os.path.basename(f).startswith('all_')]
station_files = [] 

if prioritize: 
    print(f"Gathering station coordinates for priority states: {PRIORITY_STATES}...")
    for f in all_station_files:
        base = os.path.basename(f)
        if any(base.startswith(f"{state}_") for state in PRIORITY_STATES):
            station_files.append(f)
else:
    print("Gathering ALL station coordinates across the USCRN network...")
    station_files = all_station_files 

station_meta = []
for stn_file in station_files:
    stn_name = os.path.basename(stn_file).replace('.csv', '')
    df_temp = pd.read_csv(stn_file, nrows=1)
    if 'latitude' in df_temp.columns and 'longitude' in df_temp.columns:
        station_meta.append({
            'Station': stn_name,
            'lat': df_temp['latitude'].iloc[0],
            'lon': df_temp['longitude'].iloc[0]
        })

df_meta = pd.DataFrame(station_meta)
stn_names = df_meta['Station'].values
print(f"Found {len(df_meta)} valid stations.")

# ==========================================
# 2. FIND & BATCH NLDAS FILES BY YEAR
# ==========================================
nldas_files = sorted(glob.glob(os.path.join(NLDAS_DIR, '*', '*.nc')))
print(f"Found {len(nldas_files)} total NLDAS files.")

print("Batching files by year...")
files_by_year = defaultdict(list)
for f in nldas_files:
    try:
        year = os.path.basename(f).split('.')[1][1:5]
        files_by_year[year].append(f)
    except IndexError:
        continue

# ==========================================
# 3. RESUME LOGIC (SKIP COMPLETED YEARS)
# ==========================================
tasks = []
for year, files in files_by_year.items():
    year_output_file = os.path.join(INTERMEDIATE_DIR, f"{year}_extracted.json")
    
    if os.path.exists(year_output_file):
        print(f"  [SKIP] Year {year} is already 100% processed. Skipping.")
    else:
        tasks.append((year, files, year_output_file))

print(f"\n{len(tasks)} years left to process out of {len(files_by_year)} total years.")

if len(tasks) > 0:
    # ==========================================
    # 4. PRE-COMPUTE GRID INDICES
    # ==========================================
    print("Pre-computing nearest grid indices...")
    with xr.open_dataset(nldas_files[0], engine='netcdf4') as ds_ref:
        lat_var = 'lat' if 'lat' in ds_ref.coords else 'latitude'
        lon_var = 'lon' if 'lon' in ds_ref.coords else 'longitude'
        grid_lats = ds_ref[lat_var].values
        grid_lons = ds_ref[lon_var].values

    lat_idxs = [np.abs(grid_lats - stn_lat).argmin() for stn_lat in df_meta['lat']]
    lon_idxs = [np.abs(grid_lons - stn_lon).argmin() for stn_lon in df_meta['lon']]

    # ==========================================
    # 5. THE BULLETPROOF YEARLY WORKER FUNCTION
    # ==========================================
    def process_single_year(batch_data):
        year, files, out_path = batch_data
        total_files = len(files)
        
        # Define a partial checkpoint path
        partial_path = out_path.replace('_extracted.json', '_partial.json')
        year_results = {stn: {} for stn in stn_names}
        
        # --- NEW: Load partial progress if it exists ---
        if os.path.exists(partial_path):
            print(f"  -> Worker RESUMING Year {year} from partial checkpoint...", flush=True)
            try:
                with open(partial_path, 'r') as jf:
                    year_results = json.load(jf)
            except json.JSONDecodeError:
                print(f"  -> Warning: Corrupt partial file for {year}, starting fresh.", flush=True)
                year_results = {stn: {} for stn in stn_names}
        else:
            print(f"  -> Worker started on Year {year} ({total_files} files)...", flush=True)
            
        error_count = 0
        
        for i, f in enumerate(files):
            try:
                basename = os.path.basename(f)
                date_str = basename.split('.')[1][1:]  
                yearmonth = date_str[:6]               
                day = date_str   
                
                # --- NEW: Skip if this day is already processed ---
                # We check the first station as a proxy. If it has data, we skip the file.
                first_stn = stn_names[0]
                if yearmonth in year_results[first_stn] and day in year_results[first_stn][yearmonth]:
                    continue
                
                with nc.Dataset(f, 'r') as root:
                    tair_var = root.variables[NLDAS_TMP]
                    qair_var = root.variables[NLDAS_SPFH]
                    psurf_var = root.variables[NLDAS_PSURF]
                    
                    for stn_name, y_idx, x_idx in zip(stn_names, lat_idxs, lon_idxs):
                        stn_tair = tair_var[:, y_idx, x_idx].filled(np.nan)
                        stn_qair = qair_var[:, y_idx, x_idx].filled(np.nan)
                        stn_psurf = psurf_var[:, y_idx, x_idx].filled(np.nan)
                        
                        if yearmonth not in year_results[stn_name]:
                            year_results[stn_name][yearmonth] = {}
                            
                        year_results[stn_name][yearmonth][day] = {
                            'tair': stn_tair.tolist(),
                            'qair': stn_qair.tolist(),
                            'psurf': stn_psurf.tolist()
                        }
                        
            except Exception as e:
                error_count += 1
                
            # --- NEW: Save a partial checkpoint every 50 files ---
            if (i + 1) % 50 == 0:
                temp_partial = partial_path + ".tmp"
                with open(temp_partial, 'w') as jf:
                    json.dump(year_results, jf)
                os.rename(temp_partial, partial_path)
                print(f"     Year {year} progress: {i + 1}/{total_files} files processed & checkpointed.", flush=True)
                
        # --- END OF YEAR: Save final and cleanup ---
        temp_path = out_path + ".tmp"
        with open(temp_path, 'w') as jf:
            json.dump(year_results, jf)
        os.rename(temp_path, out_path) # Safely rename to final
        
        # Remove the partial checkpoint file now that we are 100% done
        if os.path.exists(partial_path):
            os.remove(partial_path)
            
        print(f"  <- Worker FINISHED and SAVED Year {year}. (Errors: {error_count})", flush=True)
        return year

    # ==========================================
    # 6. EXECUTE PARALLEL BATCHES
    # ==========================================
    if __name__ == '__main__':
        print(f"\nStarting Batched PARALLEL extraction on {NUM_WORKERS} cores...")
        
        with Pool(processes=NUM_WORKERS) as pool:
            for completed_year in pool.imap_unordered(process_single_year, tasks):
                pass 

# ==========================================
# 7. FINAL MERGE OF ALL CHECKPOINTS
# ==========================================
if __name__ == '__main__':
    print("\nMerging all completed years into the final JSON...")
    
    master_data = {stn: {} for stn in stn_names}
    completed_files = glob.glob(os.path.join(INTERMEDIATE_DIR, '*_extracted.json'))
    
    for c_file in completed_files:
        with open(c_file, 'r') as jf:
            year_data = json.load(jf)
            for stn in stn_names:
                if stn in year_data:
                    master_data[stn].update(year_data[stn])

    with open(FINAL_JSON, 'w') as jf:
        json.dump(master_data, jf)

    print(f"Extraction and Merge complete! Final data saved to {FINAL_JSON}")