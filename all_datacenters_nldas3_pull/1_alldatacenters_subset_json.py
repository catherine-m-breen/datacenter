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

# import os
# import glob
# import json
# import numpy as np
# import pandas as pd
# import xarray as xr
# import netCDF4 as nc
# import warnings
# from multiprocessing import Pool, cpu_count
# from collections import defaultdict

# warnings.filterwarnings('ignore')

# # ==========================================
# # CONFIGURATION
# # ==========================================
# NLDAS_DIR = '/discover/nobackup/projects/eis_nldas3/DATA/forcing/hourly'
# DATACENTER_CSV = '/discover/nobackup/cmbreen/datacenters/data/im3_open_source_data_center_atlas_v2026.02.09.csv'
# OUTPUT_DIR = '/discover/nobackup/cmbreen/datacenters/JSON_VERSION'
# CHK_DIR = os.path.join(OUTPUT_DIR, '.checkpoints') # Hidden folder for intermediate monthly files

# # --- TEST MODE SETTINGS ---
# # Set TARGET_STATES = [] to run all states
# TARGET_STATES = ['IA'] # VA 
# # Set TEST_YEAR = None to run all years
# TEST_YEAR = '2023' 

# slurm_cpus = os.environ.get('SLURM_CPUS_PER_TASK')
# NUM_WORKERS = int(slurm_cpus) if slurm_cpus else max(1, cpu_count() - 2)

# # ==========================================
# # 1. GATHER DATACENTER COORDINATES & FOLDERS
# # ==========================================
# print(f"Gathering datacenter coordinates from IM3 Atlas...")
# df_dc = pd.read_csv(DATACENTER_CSV)

# if TARGET_STATES:
#     df_dc = df_dc[df_dc['state_abb'].isin(TARGET_STATES)].copy()

# df_meta = pd.DataFrame({
#     'Datacenter_ID': df_dc['id'].astype(str),
#     'State': df_dc['state_abb'],
#     'lat': df_dc['lat'],
#     'lon': df_dc['lon']
# })

# dc_ids = df_meta['Datacenter_ID'].values
# dc_to_state = dict(zip(df_meta['Datacenter_ID'], df_meta['State']))

# print(f"Total datacenters found for processing: {len(df_meta)}")

# # Create the necessary directories
# for dc in dc_ids:
#     state = dc_to_state[dc]
#     os.makedirs(os.path.join(OUTPUT_DIR, state), exist_ok=True)
#     os.makedirs(os.path.join(CHK_DIR, state, dc), exist_ok=True)

# # ==========================================
# # 2. FIND & BATCH NLDAS FILES 
# # ==========================================
# nldas_files = sorted(glob.glob(os.path.join(NLDAS_DIR, '*', '*.nc')))
# print(f"Found {len(nldas_files)} total NLDAS files on disk.")

# files_by_month = defaultdict(list)
# for f in nldas_files:
#     try:
#         year_month = os.path.basename(f).split('.')[1][1:7]
#         # If testing a specific year, skip the others
#         if TEST_YEAR and not year_month.startswith(TEST_YEAR):
#             continue
#         files_by_month[year_month].append(f)
#     except Exception:
#         continue

# print(f"Months queued for processing: {list(files_by_month.keys())}")

# # ==========================================
# # 3. PRE-COMPUTE NEAREST NEIGHBOR INDICES
# # ==========================================
# print("Pre-computing nearest neighbor grid indices for each datacenter...")
# dc_indices = {}

# with xr.open_dataset(nldas_files[0], engine='netcdf4') as ds_ref:
#     lat_var = 'lat' if 'lat' in ds_ref.coords else 'latitude'
#     lon_var = 'lon' if 'lon' in ds_ref.coords else 'longitude'
#     grid_lats = ds_ref[lat_var].values
#     grid_lons = ds_ref[lon_var].values

# for _, row in df_meta.iterrows():
#     dc = row['Datacenter_ID']
#     y_idx = int(np.abs(grid_lats - row['lat']).argmin())
#     x_idx = int(np.abs(grid_lons - row['lon']).argmin())
#     dc_indices[dc] = {'y': y_idx, 'x': x_idx}

# # ==========================================
# # 4. MONTHLY WORKER FUNCTION 
# # ==========================================
# def process_single_month(batch_data):
#     month, files = batch_data
    
#     # Quick Checkpoint Check
#     all_done = True
#     for dc in dc_ids:
#         state = dc_to_state[dc]
#         if not os.path.exists(os.path.join(CHK_DIR, state, dc, f"{month}.json")):
#             all_done = False
#             break
            
#     if all_done:
#         return month, True 
    
#     # Structure: month_data[dc][month][date_str] = {'tair': [], ...}
#     month_data = {dc: {month: {}} for dc in dc_ids}

#     # Extract Data
#     for f in files:
#         basename = os.path.basename(f)
#         try:
#             date_str = basename.split('.')[1][1:] # e.g., '20230101'
            
#             with nc.Dataset(f, 'r') as root:
#                 # Load fully into memory for speed
#                 t_grid = root.variables['Tair'][:].squeeze()
#                 q_grid = root.variables['Qair'][:].squeeze()
#                 p_grid = root.variables['PSurf'][:].squeeze()
#                 r_grid = root.variables['Rainf'][:].squeeze()
#                 wn_grid = root.variables['Wind_N'][:].squeeze()
#                 we_grid = root.variables['Wind_E'][:].squeeze()
                
#                 for dc in dc_ids:
#                     idx = dc_indices[dc]
#                     y, x = idx['y'], idx['x']
                    
#                     if date_str not in month_data[dc][month]:
#                         month_data[dc][month][date_str] = {
#                             'tair': [], 'qair': [], 'psurf': [],
#                             'rainf': [], 'wind_n': [], 'wind_e': []
#                         }
                        
#                     month_data[dc][month][date_str]['tair'].append(float(t_grid[y, x]))
#                     month_data[dc][month][date_str]['qair'].append(float(q_grid[y, x]))
#                     month_data[dc][month][date_str]['psurf'].append(float(p_grid[y, x]))
#                     month_data[dc][month][date_str]['rainf'].append(float(r_grid[y, x]))
#                     month_data[dc][month][date_str]['wind_n'].append(float(wn_grid[y, x]))
#                     month_data[dc][month][date_str]['wind_e'].append(float(we_grid[y, x]))
                    
#         except Exception:
#             continue
            
#     # Write Checkpoints (1 per DC per month)
#     for dc in dc_ids:
#         if month_data[dc][month]:  
#             state = dc_to_state[dc]
#             chk_path = os.path.join(CHK_DIR, state, dc, f"{month}.json")
            
#             tmp_out = chk_path + ".tmp"
#             with open(tmp_out, 'w') as jf:
#                 # Notice we just save the month dict directly here for easier merging later
#                 json.dump(month_data[dc], jf) 
#             os.replace(tmp_out, chk_path)
        
#     return month, False

# # ==========================================
# # 5. EXECUTE & ASSEMBLE
# # ==========================================
# if __name__ == '__main__':
#     print(f"\n🚀 Starting extraction on {NUM_WORKERS} cores...")
    
#     tasks = list(files_by_month.items())
    
#     with Pool(processes=NUM_WORKERS) as pool:
#         for month, from_checkpoint in pool.imap_unordered(process_single_month, tasks):
#             if from_checkpoint:
#                 print(f"  - Skipped month {month} (found in checkpoints).")
#             else:
#                 print(f"  - Finished extracting month: {month}")

#     print("\n🧩 Parallel extraction complete! Assembling 'allyears' JSON files...")
    
#     for dc in dc_ids:
#         state = dc_to_state[dc]
#         final_file_path = os.path.join(OUTPUT_DIR, state, f"{dc}_allyears.json")
        
#         # Grab all the monthly checkpoints we just made for this datacenter
#         chk_files = sorted(glob.glob(os.path.join(CHK_DIR, state, dc, "*.json")))
        
#         if not chk_files:
#             continue
            
#         # Combine them all into one master dictionary
#         all_years_data = {dc: {}}
#         for cf in chk_files:
#             with open(cf, 'r') as f:
#                 month_dict = json.load(f)
#                 all_years_data[dc].update(month_dict)
                
#         # Save the final file!
#         with open(final_file_path, 'w') as f:
#             json.dump(all_years_data, f)
            
#         print(f"  -> Saved {final_file_path}")

#     print(f"\n✅ All tasks complete! Final JSONs are ready in `{OUTPUT_DIR}`.")

'''
NLDAS-3 Nearest-Point Extraction (Direct to JSON)

- Target Variables: Tair, Qair, PSurf, Rainf, Wind_N, Wind_E
- Organizes cleanly into: JSON_VERSION / State / {DatacenterID}_allyears.json
- FIXED: Prevents Multiprocessing I/O storms by passing arguments securely.
'''

# import os
# import glob
# import json
# import numpy as np
# import pandas as pd
# import xarray as xr
# import netCDF4 as nc
# import warnings
# from multiprocessing import Pool, cpu_count
# from collections import defaultdict

# warnings.filterwarnings('ignore')

# # ==========================================
# # CONFIGURATION
# # ==========================================
# NLDAS_DIR = '/discover/nobackup/projects/eis_nldas3/DATA/forcing/hourly'
# DATACENTER_CSV = '/discover/nobackup/cmbreen/datacenters/data/im3_open_source_data_center_atlas_v2026.02.09.csv'
# OUTPUT_DIR = '/discover/nobackup/cmbreen/datacenters/JSON_VERSION'
# CHK_DIR = os.path.join(OUTPUT_DIR, '.checkpoints') 

# TARGET_STATES = ['IA'] 
# TEST_YEAR = '2023' 

# slurm_cpus = os.environ.get('SLURM_CPUS_PER_TASK')
# NUM_WORKERS = int(slurm_cpus) if slurm_cpus else max(1, cpu_count() - 2)

# # ==========================================
# # MONTHLY WORKER FUNCTION (Only runs inside workers)
# # ==========================================
# def process_single_month(args):
#     # Unpack securely passed arguments
#     month, files, dc_ids, dc_to_state, dc_indices = args
    
#     all_done = True
#     for dc in dc_ids:
#         state = dc_to_state[dc]
#         if not os.path.exists(os.path.join(CHK_DIR, state, dc, f"{month}.json")):
#             all_done = False
#             break
            
#     if all_done:
#         return month, True 
    
#     month_data = {dc: {month: {}} for dc in dc_ids}

#     for f in files:
#         basename = os.path.basename(f)
#         try:
#             date_str = basename.split('.')[1][1:] 
            
#             with nc.Dataset(f, 'r') as root:
#                 t_grid = root.variables['Tair'][:].squeeze()
#                 q_grid = root.variables['Qair'][:].squeeze()
#                 p_grid = root.variables['PSurf'][:].squeeze()
#                 r_grid = root.variables['Rainf'][:].squeeze()
#                 wn_grid = root.variables['Wind_N'][:].squeeze()
#                 we_grid = root.variables['Wind_E'][:].squeeze()
                
#                 for dc in dc_ids:
#                     idx = dc_indices[dc]
#                     y, x = idx['y'], idx['x']
                    
#                     if date_str not in month_data[dc][month]:
#                         month_data[dc][month][date_str] = {
#                             'tair': [], 'qair': [], 'psurf': [],
#                             'rainf': [], 'wind_n': [], 'wind_e': []
#                         }
                        
#                     month_data[dc][month][date_str]['tair'].append(float(t_grid[y, x]))
#                     month_data[dc][month][date_str]['qair'].append(float(q_grid[y, x]))
#                     month_data[dc][month][date_str]['psurf'].append(float(p_grid[y, x]))
#                     month_data[dc][month][date_str]['rainf'].append(float(r_grid[y, x]))
#                     month_data[dc][month][date_str]['wind_n'].append(float(wn_grid[y, x]))
#                     month_data[dc][month][date_str]['wind_e'].append(float(we_grid[y, x]))
                    
#         except Exception:
#             continue
            
#     for dc in dc_ids:
#         if month_data[dc][month]:  
#             state = dc_to_state[dc]
#             chk_path = os.path.join(CHK_DIR, state, dc, f"{month}.json")
            
#             tmp_out = chk_path + ".tmp"
#             with open(tmp_out, 'w') as jf:
#                 json.dump(month_data[dc], jf) 
#             os.replace(tmp_out, chk_path)
        
#     return month, False

# # ==========================================
# # MAIN EXECUTION THREAD (Runs exactly once!)
# # ==========================================
# if __name__ == '__main__':
    
#     # 1. Gather Coordinates & Create Folders
#     print("Gathering datacenter coordinates from IM3 Atlas...")
#     df_dc = pd.read_csv(DATACENTER_CSV)

#     if TARGET_STATES:
#         df_dc = df_dc[df_dc['state_abb'].isin(TARGET_STATES)].copy()

#     dc_ids = df_dc['id'].astype(str).values
#     dc_to_state = dict(zip(dc_ids, df_dc['state_abb']))

#     print(f"Total datacenters found for processing: {len(dc_ids)}")

#     for dc in dc_ids:
#         state = dc_to_state[dc]
#         os.makedirs(os.path.join(OUTPUT_DIR, state), exist_ok=True)
#         os.makedirs(os.path.join(CHK_DIR, state, dc), exist_ok=True)

#     # 2. Find Files
#     nldas_files = sorted(glob.glob(os.path.join(NLDAS_DIR, '*', '*.nc')))
    
#     files_by_month = defaultdict(list)
#     for f in nldas_files:
#         try:
#             year_month = os.path.basename(f).split('.')[1][1:7]
#             if TEST_YEAR and not year_month.startswith(TEST_YEAR):
#                 continue
#             files_by_month[year_month].append(f)
#         except Exception:
#             continue

#     print(f"Months queued for processing: {list(files_by_month.keys())}")

#     # 3. Pre-Compute Grid Indices
#     print("Pre-computing nearest neighbor grid indices for each datacenter...")
#     dc_indices = {}

#     with xr.open_dataset(nldas_files[0], engine='netcdf4') as ds_ref:
#         lat_var = 'lat' if 'lat' in ds_ref.coords else 'latitude'
#         lon_var = 'lon' if 'lon' in ds_ref.coords else 'longitude'
#         grid_lats = ds_ref[lat_var].values
#         grid_lons = ds_ref[lon_var].values

#     for _, row in df_dc.iterrows():
#         dc = str(row['id'])
#         y_idx = int(np.abs(grid_lats - row['lat']).argmin())
#         x_idx = int(np.abs(grid_lons - row['lon']).argmin())
#         dc_indices[dc] = {'y': y_idx, 'x': x_idx}

#     # 4. Execute on Pool
#     # Securely pass the pre-computed dictionaries in the tasks list
#     print(f"\n🚀 Starting extraction on {NUM_WORKERS} cores...")
#     tasks = [(month, files, dc_ids, dc_to_state, dc_indices) for month, files in files_by_month.items()]
    
#     with Pool(processes=NUM_WORKERS) as pool:
#         for month, from_checkpoint in pool.imap_unordered(process_single_month, tasks):
#             if from_checkpoint:
#                 print(f"  - Skipped month {month} (found in checkpoints).")
#             else:
#                 print(f"  - Finished extracting month: {month}")

#     # 5. Assemble the final files
#     print("\n🧩 Parallel extraction complete! Assembling 'allyears' JSON files...")
#     for dc in dc_ids:
#         state = dc_to_state[dc]
#         final_file_path = os.path.join(OUTPUT_DIR, state, f"{dc}_allyears.json")
        
#         chk_files = sorted(glob.glob(os.path.join(CHK_DIR, state, dc, "*.json")))
#         if not chk_files:
#             continue
            
#         all_years_data = {dc: {}}
#         for cf in chk_files:
#             with open(cf, 'r') as f:
#                 all_years_data[dc].update(json.load(f))
                
#         with open(final_file_path, 'w') as f:
#             json.dump(all_years_data, f)

#     print(f"\n✅ All tasks complete! Final JSONs are ready in `{OUTPUT_DIR}`.")


'''

NLDAS-3 Nearest-Point Extraction (Direct to JSON)

- Architecture mimics the successful USCRN extraction (ProcessPoolExecutor)
- Grouped by YEAR to minimize spawning overhead
- Target Variables: Tair, Qair, PSurf, Rainf, Wind_N, Wind_E
- Organizes cleanly into: JSON_VERSION / State / {DatacenterID}_allyears.json

okay we switched to years not datacenters

'''

import os
import glob
import json
import numpy as np
import pandas as pd
import xarray as xr
import netCDF4 as nc
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing
from collections import defaultdict

warnings.filterwarnings('ignore')

# ==========================================
# CONFIGURATION
# ==========================================
NLDAS_DIR = '/discover/nobackup/projects/eis_nldas3/DATA/forcing/hourly'
DATACENTER_CSV = '/discover/nobackup/cmbreen/datacenters/data/im3_open_source_data_center_atlas_v2026.02.09.csv'
OUTPUT_DIR = '/discover/nobackup/cmbreen/datacenters/JSON_VERSION'
CHK_DIR = os.path.join(OUTPUT_DIR, '.checkpoints') 

TARGET_STATES = ['IA']  # Set to [] to run all states
TEST_YEAR = '2023'      # Set to None to run all available years

# ==========================================
# PARALLEL WORKER FUNCTION (Executes per YEAR)
# ==========================================
def process_year(worker_payload):
    year, files, dc_info_list, chk_dir = worker_payload
    
    # 1. Quick check if this year is already processed for all datacenters
    all_done = True
    for dc in dc_info_list:
        if not os.path.exists(os.path.join(chk_dir, dc['state'], dc['id'], f"{year}.json")):
            all_done = False
            break
            
    if all_done:
        return year, True, len(files)
        
    # 2. Initialize the nested dictionary
    # format: year_data[dc_id][yyyymm][yyyymmdd] = {'tair': [], ...}
    year_data = {dc['id']: {} for dc in dc_info_list}
    processed_count = 0
    
    # 3. Read through the year's files sequentially (very fast when local)
    for f in files:
        basename = os.path.basename(f)
        try:
            date_str = basename.split('.')[1][1:] # e.g., '20230101'
            ym_str = date_str[:6]                 # e.g., '202301'
            
            with nc.Dataset(f, 'r') as root:
                # Load fully into memory for speed
                t_grid = root.variables['Tair'][:].squeeze()
                q_grid = root.variables['Qair'][:].squeeze()
                p_grid = root.variables['PSurf'][:].squeeze()
                r_grid = root.variables['Rainf'][:].squeeze()
                wn_grid = root.variables['Wind_N'][:].squeeze()
                we_grid = root.variables['Wind_E'][:].squeeze()
                
                for dc in dc_info_list:
                    dc_id = dc['id']
                    y, x = dc['y'], dc['x']
                    
                    if ym_str not in year_data[dc_id]:
                        year_data[dc_id][ym_str] = {}
                    if date_str not in year_data[dc_id][ym_str]:
                        year_data[dc_id][ym_str][date_str] = {
                            'tair': [], 'qair': [], 'psurf': [],
                            'rainf': [], 'wind_n': [], 'wind_e': []
                        }
                        
                    year_data[dc_id][ym_str][date_str]['tair'].append(float(t_grid[y, x]))
                    year_data[dc_id][ym_str][date_str]['qair'].append(float(q_grid[y, x]))
                    year_data[dc_id][ym_str][date_str]['psurf'].append(float(p_grid[y, x]))
                    year_data[dc_id][ym_str][date_str]['rainf'].append(float(r_grid[y, x]))
                    year_data[dc_id][ym_str][date_str]['wind_n'].append(float(wn_grid[y, x]))
                    year_data[dc_id][ym_str][date_str]['wind_e'].append(float(we_grid[y, x]))
                    
            processed_count += 1
            processed_count += 1
            if processed_count % 1000 == 0:
                print(f"  [Year {year} Worker] Read {processed_count} files...", flush=True)
        except Exception:
            # Skip corrupted hours silently
            continue
            
    # 4. Save yearly checkpoints per datacenter
    for dc in dc_info_list:
        dc_id = dc['id']
        if year_data[dc_id]:  
            chk_path = os.path.join(chk_dir, dc['state'], dc_id, f"{year}.json")
            tmp_out = chk_path + ".tmp"
            with open(tmp_out, 'w') as jf:
                json.dump(year_data[dc_id], jf)
            os.replace(tmp_out, chk_path)
            
    return year, False, processed_count

# ==========================================
# MAIN EXECUTION THREAD
# ==========================================
if __name__ == '__main__':
    print("="*60)
    print("🚀 NLDAS-3 DATACENTER POINT EXTRACTION")
    print("="*60)
    
    # 1. Gather Coordinates
    print("1. Gathering datacenter coordinates from IM3 Atlas...")
    df_dc = pd.read_csv(DATACENTER_CSV)

    if TARGET_STATES:
        df_dc = df_dc[df_dc['state_abb'].isin(TARGET_STATES)].copy()

    # 2. Find Files (Grouped by Year now)
    print("2. Locating NLDAS-3 forcing files...")
    nldas_files = sorted(glob.glob(os.path.join(NLDAS_DIR, '*', '*.nc')))
    
    files_by_year = defaultdict(list)
    for f in nldas_files:
        try:
            year = os.path.basename(f).split('.')[1][1:5]
            if TEST_YEAR and year != TEST_YEAR:
                continue
            files_by_year[year].append(f)
        except Exception:
            continue

    print(f"   -> Found data for {len(files_by_year)} target year(s).")

    # 3. Pre-Compute Grid Indices safely before spawning workers
    print("3. Pre-computing spatial grid coordinates (Nearest Neighbor)...")
    dc_info_list = []
    
    with xr.open_dataset(nldas_files[0], engine='netcdf4') as ds_ref:
        lat_var = 'lat' if 'lat' in ds_ref.coords else 'latitude'
        lon_var = 'lon' if 'lon' in ds_ref.coords else 'longitude'
        grid_lats = ds_ref[lat_var].values
        grid_lons = ds_ref[lon_var].values

    for _, row in df_dc.iterrows():
        dc_id = str(row['id'])
        state = row['state_abb']
        y_idx = int(np.abs(grid_lats - row['lat']).argmin())
        x_idx = int(np.abs(grid_lons - row['lon']).argmin())
        
        # Package into a lightweight dictionary for the workers
        dc_info_list.append({'id': dc_id, 'state': state, 'y': y_idx, 'x': x_idx})
        
        # Create directories
        os.makedirs(os.path.join(OUTPUT_DIR, state), exist_ok=True)
        os.makedirs(os.path.join(CHK_DIR, state, dc_id), exist_ok=True)

    print(f"   -> Successfully mapped {len(dc_info_list)} datacenters.")

    # 4. Generate Work Payloads
    payloads = []
    for year, files in files_by_year.items():
        payloads.append((year, files, dc_info_list, CHK_DIR))

    # Safely limit cores (just like your USCRN script) to prevent filesystem overload
    slurm_cpus = int(os.environ.get('SLURM_CPUS_PER_TASK', multiprocessing.cpu_count()))
    max_cores = min(slurm_cpus, len(payloads), 32)
    
    print(f"\n*** Starting Parallel Processing on {max_cores} Cores ***")
    
    # 5. ProcessPoolExecutor (Safe from HDF5 Deadlocks)
    with ProcessPoolExecutor(max_workers=max_cores) as executor:
        futures = [executor.submit(process_year, p) for p in payloads]
        
        for i, future in enumerate(as_completed(futures)):
            year_done, was_skipped, f_count = future.result()
            status = "Skipped (Existing)" if was_skipped else f"Extracted {f_count} files"
            
            # This prints over the same line repeatedly so it looks like your USCRN output
            print(f"Processed Year {i+1}/{len(payloads)}: [ {year_done} ] - {status}".ljust(60), end='\r')

    # 6. Final Assembly
    print("\n\n🧩 Parallel extraction complete! Assembling 'allyears' JSON files...")
    
    for dc in dc_info_list:
        dc_id = dc['id']
        state = dc['state']
        
        final_file_path = os.path.join(OUTPUT_DIR, state, f"{dc_id}_allyears.json")
        chk_files = sorted(glob.glob(os.path.join(CHK_DIR, state, dc_id, "*.json")))
        
        if not chk_files:
            continue
            
        all_years_data = {dc_id: {}}
        for cf in chk_files:
            with open(cf, 'r') as f:
                # Update merges all the different year-months together seamlessly
                all_years_data[dc_id].update(json.load(f))
                
        with open(final_file_path, 'w') as f:
            json.dump(all_years_data, f)

    print(f"\n✅ All tasks complete! Master JSONs are saved in `{OUTPUT_DIR}`")
    print("="*60)