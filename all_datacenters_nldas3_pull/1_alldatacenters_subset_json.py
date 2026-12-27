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

# import os
# import glob
# import json
# import numpy as np
# import pandas as pd
# import xarray as xr
# import netCDF4 as nc
# import warnings
# from concurrent.futures import ProcessPoolExecutor, as_completed
# import multiprocessing
# from collections import defaultdict

# warnings.filterwarnings('ignore')

# # ==========================================
# # CONFIGURATION
# # ==========================================
# NLDAS_DIR = '/discover/nobackup/projects/eis_nldas3/DATA/forcing/hourly'
# DATACENTER_CSV = '/discover/nobackup/cmbreen/datacenters/data/im3_open_source_data_center_atlas_v2026.02.09.csv'
# OUTPUT_DIR = '/discover/nobackup/cmbreen/datacenters/JSON_VERSION'
# CHK_DIR = os.path.join(OUTPUT_DIR, '.checkpoints') 

# TARGET_STATES = ['IA']  # Set to [] to run all states
# TEST_YEAR = '2023'      # Set to None to run all available years

# # ==========================================
# # PARALLEL WORKER FUNCTION (Executes per YEAR)
# # ==========================================
# def process_year(worker_payload):
#     year, files, dc_info_list, chk_dir = worker_payload
    
#     # 1. Quick check if this year is already processed for all datacenters
#     all_done = True
#     for dc in dc_info_list:
#         if not os.path.exists(os.path.join(chk_dir, dc['state'], dc['id'], f"{year}.json")):
#             all_done = False
#             break
            
#     if all_done:
#         return year, True, len(files)
        
#     # 2. Initialize the nested dictionary
#     # format: year_data[dc_id][yyyymm][yyyymmdd] = {'tair': [], ...}
#     year_data = {dc['id']: {} for dc in dc_info_list}
#     processed_count = 0
    
#     # 3. Read through the year's files sequentially (very fast when local)
#     for f in files:
#         basename = os.path.basename(f)
#         try:
#             date_str = basename.split('.')[1][1:] # e.g., '20230101'
#             ym_str = date_str[:6]                 # e.g., '202301'
            
#             with nc.Dataset(f, 'r') as root:
#                 # Load fully into memory for speed
#                 t_grid = root.variables['Tair'][:].squeeze()
#                 q_grid = root.variables['Qair'][:].squeeze()
#                 p_grid = root.variables['PSurf'][:].squeeze()
#                 r_grid = root.variables['Rainf'][:].squeeze()
#                 wn_grid = root.variables['Wind_N'][:].squeeze()
#                 we_grid = root.variables['Wind_E'][:].squeeze()
                
#                 for dc in dc_info_list:
#                     dc_id = dc['id']
#                     y, x = dc['y'], dc['x']
                    
#                     if ym_str not in year_data[dc_id]:
#                         year_data[dc_id][ym_str] = {}
#                     if date_str not in year_data[dc_id][ym_str]:
#                         year_data[dc_id][ym_str][date_str] = {
#                             'tair': [], 'qair': [], 'psurf': [],
#                             'rainf': [], 'wind_n': [], 'wind_e': []
#                         }
                        
#                     year_data[dc_id][ym_str][date_str]['tair'].append(float(t_grid[y, x]))
#                     year_data[dc_id][ym_str][date_str]['qair'].append(float(q_grid[y, x]))
#                     year_data[dc_id][ym_str][date_str]['psurf'].append(float(p_grid[y, x]))
#                     year_data[dc_id][ym_str][date_str]['rainf'].append(float(r_grid[y, x]))
#                     year_data[dc_id][ym_str][date_str]['wind_n'].append(float(wn_grid[y, x]))
#                     year_data[dc_id][ym_str][date_str]['wind_e'].append(float(we_grid[y, x]))
                    
#             processed_count += 1
#             processed_count += 1
#             if processed_count % 1000 == 0:
#                 print(f"  [Year {year} Worker] Read {processed_count} files...", flush=True)
#         except Exception:
#             # Skip corrupted hours silently
#             continue
            
#     # 4. Save yearly checkpoints per datacenter
#     for dc in dc_info_list:
#         dc_id = dc['id']
#         if year_data[dc_id]:  
#             chk_path = os.path.join(chk_dir, dc['state'], dc_id, f"{year}.json")
#             tmp_out = chk_path + ".tmp"
#             with open(tmp_out, 'w') as jf:
#                 json.dump(year_data[dc_id], jf)
#             os.replace(tmp_out, chk_path)
            
#     return year, False, processed_count

# # ==========================================
# # MAIN EXECUTION THREAD
# # ==========================================
# if __name__ == '__main__':
#     print("="*60)
#     print("🚀 NLDAS-3 DATACENTER POINT EXTRACTION")
#     print("="*60)
    
#     # 1. Gather Coordinates
#     print("1. Gathering datacenter coordinates from IM3 Atlas...")
#     df_dc = pd.read_csv(DATACENTER_CSV)

#     if TARGET_STATES:
#         df_dc = df_dc[df_dc['state_abb'].isin(TARGET_STATES)].copy()

#     # 2. Find Files (Grouped by Year now)
#     print("2. Locating NLDAS-3 forcing files...")
#     nldas_files = sorted(glob.glob(os.path.join(NLDAS_DIR, '*', '*.nc')))
    
#     files_by_year = defaultdict(list)
#     for f in nldas_files:
#         try:
#             year = os.path.basename(f).split('.')[1][1:5]
#             if TEST_YEAR and year != TEST_YEAR:
#                 continue
#             files_by_year[year].append(f)
#         except Exception:
#             continue

#     print(f"   -> Found data for {len(files_by_year)} target year(s).")

#     # 3. Pre-Compute Grid Indices safely before spawning workers
#     print("3. Pre-computing spatial grid coordinates (Nearest Neighbor)...")
#     dc_info_list = []
    
#     with xr.open_dataset(nldas_files[0], engine='netcdf4') as ds_ref:
#         lat_var = 'lat' if 'lat' in ds_ref.coords else 'latitude'
#         lon_var = 'lon' if 'lon' in ds_ref.coords else 'longitude'
#         grid_lats = ds_ref[lat_var].values
#         grid_lons = ds_ref[lon_var].values

#     for _, row in df_dc.iterrows():
#         dc_id = str(row['id'])
#         state = row['state_abb']
#         y_idx = int(np.abs(grid_lats - row['lat']).argmin())
#         x_idx = int(np.abs(grid_lons - row['lon']).argmin())
        
#         # Package into a lightweight dictionary for the workers
#         dc_info_list.append({'id': dc_id, 'state': state, 'y': y_idx, 'x': x_idx})
        
#         # Create directories
#         os.makedirs(os.path.join(OUTPUT_DIR, state), exist_ok=True)
#         os.makedirs(os.path.join(CHK_DIR, state, dc_id), exist_ok=True)

#     print(f"   -> Successfully mapped {len(dc_info_list)} datacenters.")

#     # 4. Generate Work Payloads
#     payloads = []
#     for year, files in files_by_year.items():
#         payloads.append((year, files, dc_info_list, CHK_DIR))

#     # Safely limit cores (just like your USCRN script) to prevent filesystem overload
#     slurm_cpus = int(os.environ.get('SLURM_CPUS_PER_TASK', multiprocessing.cpu_count()))
#     max_cores = min(slurm_cpus, len(payloads), 32)
    
#     print(f"\n*** Starting Parallel Processing on {max_cores} Cores ***")
    
#     # 5. ProcessPoolExecutor (Safe from HDF5 Deadlocks)
#     with ProcessPoolExecutor(max_workers=max_cores) as executor:
#         futures = [executor.submit(process_year, p) for p in payloads]
        
#         for i, future in enumerate(as_completed(futures)):
#             year_done, was_skipped, f_count = future.result()
#             status = "Skipped (Existing)" if was_skipped else f"Extracted {f_count} files"
            
#             # This prints over the same line repeatedly so it looks like your USCRN output
#             print(f"Processed Year {i+1}/{len(payloads)}: [ {year_done} ] - {status}".ljust(60), end='\r')

#     # 6. Final Assembly
#     print("\n\n🧩 Parallel extraction complete! Assembling 'allyears' JSON files...")
    
#     for dc in dc_info_list:
#         dc_id = dc['id']
#         state = dc['state']
        
#         final_file_path = os.path.join(OUTPUT_DIR, state, f"{dc_id}_allyears.json")
#         chk_files = sorted(glob.glob(os.path.join(CHK_DIR, state, dc_id, "*.json")))
        
#         if not chk_files:
#             continue
            
#         all_years_data = {dc_id: {}}
#         for cf in chk_files:
#             with open(cf, 'r') as f:
#                 # Update merges all the different year-months together seamlessly
#                 all_years_data[dc_id].update(json.load(f))
                
#         with open(final_file_path, 'w') as f:
#             json.dump(all_years_data, f)

#     print(f"\n✅ All tasks complete! Master JSONs are saved in `{OUTPUT_DIR}`")
#     print("="*60)

'''

try it again 



'''

'''
NLDAS-3 Datacenter Point Extraction (Direct to JSON)

- Architecture strictly matches the successful USCRN script (multiprocessing.Pool)
- Checkpoints progress every 50 files to a _partial.json
- Target Variables: Tair, Qair, PSurf, Rainf, Wind_N, Wind_E
- Final Merge: Organizes into JSON_VERSION / State / {DatacenterID}_allyears.json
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
# INTERMEDIATE_DIR = os.path.join(OUTPUT_DIR, '.yearly_checkpoints')

# # --- TEST SETTINGS ---
# TARGET_STATES = ['IA']  # Set to [] to run ALL states
# TEST_YEAR = '2023'      # Set to None to run ALL years

# os.makedirs(INTERMEDIATE_DIR, exist_ok=True)

# slurm_cpus = os.environ.get('SLURM_CPUS_PER_TASK')
# if slurm_cpus:
#     NUM_WORKERS = int(slurm_cpus)
# else:
#     NUM_WORKERS = max(1, cpu_count() - 2)

# # ==========================================
# # 1. GATHER DATACENTER COORDINATES
# # ==========================================
# print("Gathering datacenter coordinates from IM3 Atlas...")
# df_dc = pd.read_csv(DATACENTER_CSV)

# if TARGET_STATES:
#     df_dc = df_dc[df_dc['state_abb'].isin(TARGET_STATES)].copy()

# dc_ids = df_dc['id'].astype(str).tolist()
# dc_states = df_dc['state_abb'].tolist()
# dc_lats = df_dc['lat'].tolist()
# dc_lons = df_dc['lon'].tolist()

# print(f"Found {len(dc_ids)} valid datacenters to process.")

# for state in set(dc_states):
#     os.makedirs(os.path.join(OUTPUT_DIR, state), exist_ok=True)

# # ==========================================
# # 2. FIND & BATCH NLDAS FILES BY YEAR
# # ==========================================
# nldas_files = sorted(glob.glob(os.path.join(NLDAS_DIR, '*', '*.nc')))
# print(f"Found {len(nldas_files)} total NLDAS files.")

# print("Batching files by year...")
# files_by_year = defaultdict(list)
# for f in nldas_files:
#     try:
#         year = os.path.basename(f).split('.')[1][1:5]
#         if TEST_YEAR and year != TEST_YEAR:
#             continue
#         files_by_year[year].append(f)
#     except IndexError:
#         continue

# # ==========================================
# # 3. PRE-COMPUTE GRID INDICES
# # ==========================================
# print("Pre-computing nearest grid indices...")
# with xr.open_dataset(nldas_files[0], engine='netcdf4') as ds_ref:
#     lat_var = 'lat' if 'lat' in ds_ref.coords else 'latitude'
#     lon_var = 'lon' if 'lon' in ds_ref.coords else 'longitude'
#     grid_lats = ds_ref[lat_var].values
#     grid_lons = ds_ref[lon_var].values

# lat_idxs = [int(np.abs(grid_lats - stn_lat).argmin()) for stn_lat in dc_lats]
# lon_idxs = [int(np.abs(grid_lons - stn_lon).argmin()) for stn_lon in dc_lons]

# # ==========================================
# # 4. RESUME LOGIC & PAYLOAD CREATION
# # ==========================================
# tasks = []
# for year, files in files_by_year.items():
#     year_output_file = os.path.join(INTERMEDIATE_DIR, f"{year}_extracted.json")
    
#     if os.path.exists(year_output_file):
#         print(f"  [SKIP] Year {year} is already 100% processed. Skipping.")
#     else:
#         # Pack everything safely for the workers
#         tasks.append((year, files, year_output_file, dc_ids, lat_idxs, lon_idxs))

# print(f"\n{len(tasks)} years queued for processing out of {len(files_by_year)} total target years.")

# # ==========================================
# # 5. THE BULLETPROOF YEARLY WORKER FUNCTION
# # ==========================================
# def process_single_year(batch_data):
#     year, files, out_path, wrk_dc_ids, wrk_lat_idxs, wrk_lon_idxs = batch_data
#     total_files = len(files)
    
#     partial_path = out_path.replace('_extracted.json', '_partial.json')
#     year_results = {dc: {} for dc in wrk_dc_ids}
#     processed_files = set()
    
#     # --- RESUME LOGIC (Just like USCRN) ---
#     if os.path.exists(partial_path):
#         print(f"  -> Worker RESUMING Year {year} from partial checkpoint...", flush=True)
#         try:
#             with open(partial_path, 'r') as jf:
#                 saved_state = json.load(jf)
#                 year_results = saved_state['data']
#                 processed_files = set(saved_state['processed_files'])
#         except json.JSONDecodeError:
#             print(f"  -> Warning: Corrupt partial file for {year}, starting fresh.", flush=True)
#     else:
#         print(f"  -> Worker started on Year {year} ({total_files} files)...", flush=True)
        
#     error_count = 0
    
#     for i, f in enumerate(files):
#         if f in processed_files:
#             continue
            
#         try:
#             basename = os.path.basename(f)
#             date_str = basename.split('.')[1][1:]  # e.g., 20230101
#             yearmonth = date_str[:6]               # e.g., 202301 
#             day = date_str   
            
#             with nc.Dataset(f, 'r') as root:
#                 t_grid = root.variables['Tair'][:].squeeze()
#                 q_grid = root.variables['Qair'][:].squeeze()
#                 p_grid = root.variables['PSurf'][:].squeeze()
#                 r_grid = root.variables['Rainf'][:].squeeze()
#                 wn_grid = root.variables['Wind_N'][:].squeeze()
#                 we_grid = root.variables['Wind_E'][:].squeeze()
                
#                 for dc_name, y_idx, x_idx in zip(wrk_dc_ids, wrk_lat_idxs, wrk_lon_idxs):
#                     if yearmonth not in year_results[dc_name]:
#                         year_results[dc_name][yearmonth] = {}
                        
#                     if day not in year_results[dc_name][yearmonth]:
#                         year_results[dc_name][yearmonth][day] = {
#                             'tair': [], 'qair': [], 'psurf': [],
#                             'rainf': [], 'wind_n': [], 'wind_e': []
#                         }
                    
#                     year_results[dc_name][yearmonth][day]['tair'].append(float(t_grid[y_idx, x_idx]))
#                     year_results[dc_name][yearmonth][day]['qair'].append(float(q_grid[y_idx, x_idx]))
#                     year_results[dc_name][yearmonth][day]['psurf'].append(float(p_grid[y_idx, x_idx]))
#                     year_results[dc_name][yearmonth][day]['rainf'].append(float(r_grid[y_idx, x_idx]))
#                     year_results[dc_name][yearmonth][day]['wind_n'].append(float(wn_grid[y_idx, x_idx]))
#                     year_results[dc_name][yearmonth][day]['wind_e'].append(float(we_grid[y_idx, x_idx]))
            
#             processed_files.add(f)
                    
#         except Exception:
#             error_count += 1
            
#         # --- SAVE PARTIAL CHECKPOINT EVERY 50 FILES ---
#         if (i + 1) % 50 == 0:
#             temp_partial = partial_path + ".tmp"
#             with open(temp_partial, 'w') as jf:
#                 # We save the data AND the list of processed files so we can resume flawlessly
#                 json.dump({'data': year_results, 'processed_files': list(processed_files)}, jf)
#             os.rename(temp_partial, partial_path)
#             print(f"     Year {year} progress: {i + 1}/{total_files} files processed & checkpointed.", flush=True)
            
#     # --- END OF YEAR: Save final and cleanup ---
#     temp_path = out_path + ".tmp"
#     with open(temp_path, 'w') as jf:
#         json.dump(year_results, jf)
#     os.rename(temp_path, out_path) 
    
#     if os.path.exists(partial_path):
#         os.remove(partial_path)
        
#     print(f"  <- Worker FINISHED and SAVED Year {year}. (Errors: {error_count})", flush=True)
#     return year

# # ==========================================
# # 6. EXECUTE PARALLEL BATCHES
# # ==========================================
# if __name__ == '__main__':
#     if len(tasks) > 0:
#         print(f"\n🚀 Starting Batched PARALLEL extraction on {NUM_WORKERS} cores...")
#         with Pool(processes=NUM_WORKERS) as pool:
#             for completed_year in pool.imap_unordered(process_single_year, tasks):
#                 pass 

#     # ==========================================
#     # 7. FINAL MERGE (Specific for Datacenters)
#     # ==========================================
#     print("\n🧩 Merging all completed years into final Datacenter JSONs...")
    
#     master_data = {dc: {} for dc in dc_ids}
#     completed_files = glob.glob(os.path.join(INTERMEDIATE_DIR, '*_extracted.json'))
    
#     for c_file in completed_files:
#         with open(c_file, 'r') as jf:
#             year_data = json.load(jf)
#             for dc in dc_ids:
#                 if dc in year_data:
#                     master_data[dc].update(year_data[dc])

#     # Save them exactly where you requested: JSON_VERSION > State > DatacenterID_allyears.json
#     for dc, state in zip(dc_ids, dc_states):
#         final_file = os.path.join(OUTPUT_DIR, state, f"{dc}_allyears.json")
        
#         # Wrap it up so it matches the USCRN dictionary style perfectly
#         wrapped_data = {dc: master_data[dc]}
        
#         with open(final_file, 'w') as jf:
#             json.dump(wrapped_data, jf)

#     print(f"\n✅ Extraction and Merge complete! All files saved in {OUTPUT_DIR}")

'''

assigning by month 
'''

'''
NLDAS-3 Datacenter Point Extraction (MONTHLY BATCHING)

- Batched by MONTH to maximize all 126 cores on the HPC node.
- Uses Numpy Advanced Indexing to extract all 319 points instantly.
- Checkpoints progress every 100 files to a _partial.json
- Final Merge: Organizes into JSON_VERSION / State / {DatacenterID}_allyears.json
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
# INTERMEDIATE_DIR = os.path.join(OUTPUT_DIR, '.monthly_checkpoints')

# # --- TEST SETTINGS ---
# TARGET_STATES = ['IA']  # Set to [] to run ALL states
# TEST_YEAR = '2023'      # Set to None to run ALL years

# os.makedirs(INTERMEDIATE_DIR, exist_ok=True)

# slurm_cpus = os.environ.get('SLURM_CPUS_PER_TASK')
# if slurm_cpus:
#     NUM_WORKERS = int(slurm_cpus)
# else:
#     NUM_WORKERS = max(1, cpu_count() - 2)

# # ==========================================
# # 1. GATHER DATACENTER COORDINATES
# # ==========================================
# print("Gathering datacenter coordinates from IM3 Atlas...")
# df_dc = pd.read_csv(DATACENTER_CSV)

# if TARGET_STATES:
#     df_dc = df_dc[df_dc['state_abb'].isin(TARGET_STATES)].copy()

# dc_ids = df_dc['id'].astype(str).tolist()
# dc_states = df_dc['state_abb'].tolist()
# dc_lats = df_dc['lat'].tolist()
# dc_lons = df_dc['lon'].tolist()

# print(f"Found {len(dc_ids)} valid datacenters to process.")

# for state in set(dc_states):
#     os.makedirs(os.path.join(OUTPUT_DIR, state), exist_ok=True)

# # ==========================================
# # 2. FIND & BATCH NLDAS FILES BY MONTH
# # ==========================================
# nldas_files = sorted(glob.glob(os.path.join(NLDAS_DIR, '*', '*.nc')))
# print(f"Found {len(nldas_files)} total NLDAS files.")

# print("Batching files by MONTH...")
# files_by_month = defaultdict(list)
# for f in nldas_files:
#     try:
#         basename = os.path.basename(f)
#         year = basename.split('.')[1][1:5]
#         if TEST_YEAR and year != TEST_YEAR:
#             continue
            
#         yearmonth = basename.split('.')[1][1:7] # e.g., '202301'
#         files_by_month[yearmonth].append(f)
#     except IndexError:
#         continue

# # ==========================================
# # 3. PRE-COMPUTE GRID INDICES
# # ==========================================
# print("Pre-computing nearest grid indices...")
# with xr.open_dataset(nldas_files[0], engine='netcdf4') as ds_ref:
#     lat_var = 'lat' if 'lat' in ds_ref.coords else 'latitude'
#     lon_var = 'lon' if 'lon' in ds_ref.coords else 'longitude'
#     grid_lats = ds_ref[lat_var].values
#     grid_lons = ds_ref[lon_var].values

# lat_idxs = np.array([int(np.abs(grid_lats - stn_lat).argmin()) for stn_lat in dc_lats])
# lon_idxs = np.array([int(np.abs(grid_lons - stn_lon).argmin()) for stn_lon in dc_lons])

# # ==========================================
# # 4. RESUME LOGIC & PAYLOAD CREATION
# # ==========================================
# tasks = []
# for ym, files in files_by_month.items():
#     month_output_file = os.path.join(INTERMEDIATE_DIR, f"{ym}_extracted.json")
    
#     if os.path.exists(month_output_file):
#         print(f"  [SKIP] Month {ym} is already 100% processed. Skipping.")
#     else:
#         # Pack everything safely for the workers
#         tasks.append((ym, files, month_output_file, dc_ids, lat_idxs, lon_idxs))

# print(f"\n{len(tasks)} MONTHS queued for processing on {NUM_WORKERS} cores.")

# # ==========================================
# # 5. THE BULLETPROOF MONTHLY WORKER FUNCTION
# # ==========================================
# def process_single_month(batch_data):
#     ym, files, out_path, wrk_dc_ids, wrk_lat_idxs, wrk_lon_idxs = batch_data
#     total_files = len(files)
    
#     partial_path = out_path.replace('_extracted.json', '_partial.json')
#     month_results = {dc: {ym: {}} for dc in wrk_dc_ids}
#     processed_files = set()
    
#     # --- RESUME LOGIC ---
#     if os.path.exists(partial_path):
#         try:
#             with open(partial_path, 'r') as jf:
#                 saved_state = json.load(jf)
#                 month_results = saved_state['data']
#                 processed_files = set(saved_state['processed_files'])
#         except json.JSONDecodeError:
#             pass # Start fresh if corrupt
            
#     error_count = 0
    
#     for i, f in enumerate(files):
#         if f in processed_files:
#             continue
            
#         try:
#             basename = os.path.basename(f)
#             day = basename.split('.')[1][1:] # e.g., 20230101
            
#             with nc.Dataset(f, 'r') as root:
#                 # Load whole grids
#                 t_grid = root.variables['Tair'][:].squeeze()
#                 q_grid = root.variables['Qair'][:].squeeze()
#                 p_grid = root.variables['PSurf'][:].squeeze()
#                 r_grid = root.variables['Rainf'][:].squeeze()
#                 wn_grid = root.variables['Wind_N'][:].squeeze()
#                 we_grid = root.variables['Wind_E'][:].squeeze()
                
#                 # Numpy Advanced Indexing (Grabs all datacenters instantly in 1 step!)
#                 t_vals = t_grid[wrk_lat_idxs, wrk_lon_idxs]
#                 q_vals = q_grid[wrk_lat_idxs, wrk_lon_idxs]
#                 p_vals = p_grid[wrk_lat_idxs, wrk_lon_idxs]
#                 r_vals = r_grid[wrk_lat_idxs, wrk_lon_idxs]
#                 wn_vals = wn_grid[wrk_lat_idxs, wrk_lon_idxs]
#                 we_vals = we_grid[wrk_lat_idxs, wrk_lon_idxs]
                
#                 # Assign the values rapidly in python memory
#                 for idx, dc_name in enumerate(wrk_dc_ids):
#                     if day not in month_results[dc_name][ym]:
#                         month_results[dc_name][ym][day] = {
#                             'tair': [], 'qair': [], 'psurf': [],
#                             'rainf': [], 'wind_n': [], 'wind_e': []
#                         }
                    
#                     month_results[dc_name][ym][day]['tair'].append(float(t_vals[idx]))
#                     month_results[dc_name][ym][day]['qair'].append(float(q_vals[idx]))
#                     month_results[dc_name][ym][day]['psurf'].append(float(p_vals[idx]))
#                     month_results[dc_name][ym][day]['rainf'].append(float(r_vals[idx]))
#                     month_results[dc_name][ym][day]['wind_n'].append(float(wn_vals[idx]))
#                     month_results[dc_name][ym][day]['wind_e'].append(float(we_vals[idx]))
            
#             processed_files.add(f)
                    
#         except Exception:
#             error_count += 1
            
#         # --- SAVE PARTIAL CHECKPOINT EVERY 100 FILES (Approx 4 days of data) ---
#         if (i + 1) % 100 == 0:
#             temp_partial = partial_path + ".tmp"
#             with open(temp_partial, 'w') as jf:
#                 json.dump({'data': month_results, 'processed_files': list(processed_files)}, jf)
#             os.rename(temp_partial, partial_path)
            
#     # --- END OF MONTH: Save final and cleanup ---
#     temp_path = out_path + ".tmp"
#     with open(temp_path, 'w') as jf:
#         json.dump(month_results, jf)
#     os.rename(temp_path, out_path) 
    
#     if os.path.exists(partial_path):
#         os.remove(partial_path)
        
#     print(f"  <- Finished Month {ym}. (Errors: {error_count})", flush=True)
#     return ym

# # ==========================================
# # 6. EXECUTE PARALLEL BATCHES
# # ==========================================
# if __name__ == '__main__':
#     if len(tasks) > 0:
#         print(f"\n🚀 Starting Batched PARALLEL extraction on {NUM_WORKERS} cores...")
#         with Pool(processes=NUM_WORKERS) as pool:
#             for completed_ym in pool.imap_unordered(process_single_month, tasks):
#                 pass 

#     # ==========================================
#     # 7. FINAL MERGE (Specific for Datacenters)
#     # ==========================================
#     print("\n🧩 Merging all completed months into final Datacenter JSONs...")
    
#     master_data = {dc: {} for dc in dc_ids}
#     completed_files = glob.glob(os.path.join(INTERMEDIATE_DIR, '*_extracted.json'))
    
#     for c_file in completed_files:
#         with open(c_file, 'r') as jf:
#             month_data = json.load(jf)
#             for dc in dc_ids:
#                 if dc in month_data:
#                     master_data[dc].update(month_data[dc])

#     # Save them exactly where you requested: JSON_VERSION > State > DatacenterID_allyears.json
#     for dc, state in zip(dc_ids, dc_states):
#         final_file = os.path.join(OUTPUT_DIR, state, f"{dc}_allyears.json")
        
#         # Wrap it up so it matches the USCRN dictionary style perfectly
#         wrapped_data = {dc: master_data[dc]}
        
#         with open(final_file, 'w') as jf:
#             json.dump(wrapped_data, jf)

#     print(f"\n✅ Extraction and Merge complete! All files saved in {OUTPUT_DIR}")

'''
doing it just for 1 month 1 day 1 year 
'''

'''
NLDAS-3 Datacenter Point Extraction (1-DAY TEST MODE)

- Filters to a single day (24 files) for an instant test.
- Batched by MONTH to maximize all 126 cores on the HPC node.
- Uses Numpy Advanced Indexing to extract all points instantly.
- Final Merge: Organizes into JSON_VERSION / State / {DatacenterID}_allyears.json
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
# INTERMEDIATE_DIR = os.path.join(OUTPUT_DIR, '.monthly_checkpoints')

# # --- TEST SETTINGS ---
# TARGET_STATES = []       # Set to [] to run ALL states
# TEST_DAY = None #'20230101'        # e.g. '20230101' for 1 day. Set to None for the FULL run.

# os.makedirs(INTERMEDIATE_DIR, exist_ok=True)

# slurm_cpus = os.environ.get('SLURM_CPUS_PER_TASK')
# if slurm_cpus:
#     NUM_WORKERS = int(slurm_cpus)
# else:
#     NUM_WORKERS = max(1, cpu_count() - 2)

# # ==========================================
# # 1. GATHER DATACENTER COORDINATES
# # ==========================================
# print("Gathering datacenter coordinates from IM3 Atlas...")
# df_dc = pd.read_csv(DATACENTER_CSV)

# if TARGET_STATES:
#     df_dc = df_dc[df_dc['state_abb'].isin(TARGET_STATES)].copy()

# dc_ids = df_dc['id'].astype(str).tolist()
# dc_states = df_dc['state_abb'].tolist()
# dc_lats = df_dc['lat'].tolist()
# dc_lons = df_dc['lon'].tolist()

# print(f"Found {len(dc_ids)} valid datacenters to process.")

# for state in set(dc_states):
#     os.makedirs(os.path.join(OUTPUT_DIR, state), exist_ok=True)

# # ==========================================
# # 2. FIND & BATCH NLDAS FILES BY MONTH
# # ==========================================
# nldas_files = sorted(glob.glob(os.path.join(NLDAS_DIR, '*', '*.nc')))
# print(f"Found {len(nldas_files)} total NLDAS files.")

# print("Batching files...")
# files_by_month = defaultdict(list)
# for f in nldas_files:
#     try:
#         basename = os.path.basename(f)
#         day_str = basename.split('.')[1][1:] # e.g., '20230101'
        
#         # Filter for the specific test day if provided
#         if TEST_DAY and day_str != TEST_DAY:
#             continue
            
#         yearmonth = day_str[:6] # e.g., '202301'
#         files_by_month[yearmonth].append(f)
#     except IndexError:
#         continue

# # ==========================================
# # 3. PRE-COMPUTE GRID INDICES
# # ==========================================
# print("Pre-computing nearest grid indices...")
# with xr.open_dataset(nldas_files[0], engine='netcdf4') as ds_ref:
#     lat_var = 'lat' if 'lat' in ds_ref.coords else 'latitude'
#     lon_var = 'lon' if 'lon' in ds_ref.coords else 'longitude'
#     grid_lats = ds_ref[lat_var].values
#     grid_lons = ds_ref[lon_var].values

# lat_idxs = np.array([int(np.abs(grid_lats - stn_lat).argmin()) for stn_lat in dc_lats])
# lon_idxs = np.array([int(np.abs(grid_lons - stn_lon).argmin()) for stn_lon in dc_lons])

# # ==========================================
# # 4. RESUME LOGIC & PAYLOAD CREATION
# # ==========================================
# tasks = []
# for ym, files in files_by_month.items():
#     month_output_file = os.path.join(INTERMEDIATE_DIR, f"{ym}_extracted.json")
    
#     if os.path.exists(month_output_file):
#         print(f"  [SKIP] Month {ym} is already 100% processed. Skipping.")
#     else:
#         # Pack everything safely for the workers
#         tasks.append((ym, files, month_output_file, dc_ids, lat_idxs, lon_idxs))

# print(f"\n{len(tasks)} tasks queued for processing on {NUM_WORKERS} cores.")

# # ==========================================
# # 5. THE BULLETPROOF MONTHLY WORKER FUNCTION
# # ==========================================
# def process_single_month(batch_data):
#     ym, files, out_path, wrk_dc_ids, wrk_lat_idxs, wrk_lon_idxs = batch_data
#     total_files = len(files)
    
#     partial_path = out_path.replace('_extracted.json', '_partial.json')
#     month_results = {dc: {ym: {}} for dc in wrk_dc_ids}
#     processed_files = set()
    
#     # --- RESUME LOGIC ---
#     if os.path.exists(partial_path):
#         try:
#             with open(partial_path, 'r') as jf:
#                 saved_state = json.load(jf)
#                 month_results = saved_state['data']
#                 processed_files = set(saved_state['processed_files'])
#         except json.JSONDecodeError:
#             pass # Start fresh if corrupt
            
#     error_count = 0
    
#     for i, f in enumerate(files):
#         if f in processed_files:
#             continue
            
#         try:
#             basename = os.path.basename(f)
#             day = basename.split('.')[1][1:] # e.g., 20230101
            
#             with nc.Dataset(f, 'r') as root:
#                 # Load whole grids
#                 t_grid = root.variables['Tair'][:].squeeze()
#                 q_grid = root.variables['Qair'][:].squeeze()
#                 p_grid = root.variables['PSurf'][:].squeeze()
#                 r_grid = root.variables['Rainf'][:].squeeze()
#                 wn_grid = root.variables['Wind_N'][:].squeeze()
#                 we_grid = root.variables['Wind_E'][:].squeeze()
                
#                 # Numpy Advanced Indexing (Grabs all datacenters instantly in 1 step!)
#                 t_vals = t_grid[wrk_lat_idxs, wrk_lon_idxs]
#                 q_vals = q_grid[wrk_lat_idxs, wrk_lon_idxs]
#                 p_vals = p_grid[wrk_lat_idxs, wrk_lon_idxs]
#                 r_vals = r_grid[wrk_lat_idxs, wrk_lon_idxs]
#                 wn_vals = wn_grid[wrk_lat_idxs, wrk_lon_idxs]
#                 we_vals = we_grid[wrk_lat_idxs, wrk_lon_idxs]
                
#                 # Assign the values rapidly in python memory
#                 for idx, dc_name in enumerate(wrk_dc_ids):
#                     if day not in month_results[dc_name][ym]:
#                         month_results[dc_name][ym][day] = {
#                             'tair': [], 'qair': [], 'psurf': [],
#                             'rainf': [], 'wind_n': [], 'wind_e': []
#                         }
                    
#                     month_results[dc_name][ym][day]['tair'].append(float(t_vals[idx]))
#                     month_results[dc_name][ym][day]['qair'].append(float(q_vals[idx]))
#                     month_results[dc_name][ym][day]['psurf'].append(float(p_vals[idx]))
#                     month_results[dc_name][ym][day]['rainf'].append(float(r_vals[idx]))
#                     month_results[dc_name][ym][day]['wind_n'].append(float(wn_vals[idx]))
#                     month_results[dc_name][ym][day]['wind_e'].append(float(we_vals[idx]))
            
#             processed_files.add(f)
                    
#         except Exception:
#             error_count += 1
            
#         # --- SAVE PARTIAL CHECKPOINT EVERY 100 FILES ---
#         if (i + 1) % 100 == 0:
#             temp_partial = partial_path + ".tmp"
#             with open(temp_partial, 'w') as jf:
#                 json.dump({'data': month_results, 'processed_files': list(processed_files)}, jf)
#             os.rename(temp_partial, partial_path)
            
#     # --- END OF MONTH: Save final and cleanup ---
#     temp_path = out_path + ".tmp"
#     with open(temp_path, 'w') as jf:
#         json.dump(month_results, jf)
#     os.rename(temp_path, out_path) 
    
#     if os.path.exists(partial_path):
#         os.remove(partial_path)
        
#     print(f"  <- Finished batch {ym} ({total_files} files). (Errors: {error_count})", flush=True)
#     return ym

# # ==========================================
# # 6. EXECUTE PARALLEL BATCHES
# # ==========================================
# if __name__ == '__main__':
#     if len(tasks) > 0:
#         print(f"\n🚀 Starting Batched PARALLEL extraction on {NUM_WORKERS} cores...")
#         with Pool(processes=NUM_WORKERS) as pool:
#             for completed_ym in pool.imap_unordered(process_single_month, tasks):
#                 pass 

#     # ==========================================
#     # 7. FINAL MERGE (Specific for Datacenters)
#     # ==========================================
#     print("\n🧩 Merging results into final Datacenter JSONs...")
    
#     master_data = {dc: {} for dc in dc_ids}
#     completed_files = glob.glob(os.path.join(INTERMEDIATE_DIR, '*_extracted.json'))
    
#     for c_file in completed_files:
#         with open(c_file, 'r') as jf:
#             month_data = json.load(jf)
#             for dc in dc_ids:
#                 if dc in month_data:
#                     master_data[dc].update(month_data[dc])

#     # Save them exactly where you requested: JSON_VERSION > State > DatacenterID_allyears.json
#     for dc, state in zip(dc_ids, dc_states):
#         final_file = os.path.join(OUTPUT_DIR, state, f"{dc}_allyears.json")
        
#         # Wrap it up so it matches the USCRN dictionary style perfectly
#         wrapped_data = {dc: master_data[dc]}
        
#         with open(final_file, 'w') as jf:
#             json.dump(wrapped_data, jf)

#     print(f"\n✅ Extraction and Merge complete! Check {OUTPUT_DIR}")


'''

switching framework to slurm job array, if this doesn't work make it a nohup job 


'''

'''
NLDAS-3 Datacenter Point Extraction (SLURM ARRAY VERSION)
'''
import os
import glob
import json
import numpy as np
import pandas as pd
import xarray as xr
import netCDF4 as nc
import warnings
import argparse
from collections import defaultdict
import tqdm 
import gc

warnings.filterwarnings('ignore')

# ==========================================
# CONFIGURATION
# ==========================================
NLDAS_DIR = '/discover/nobackup/projects/eis_nldas3/DATA/forcing/hourly'
DATACENTER_CSV = '/discover/nobackup/cmbreen/datacenters/data/im3_open_source_data_center_atlas_v2026.02.09.csv'
OUTPUT_DIR = '/discover/nobackup/cmbreen/datacenters/JSON_VERSION'
INTERMEDIATE_DIR = os.path.join(OUTPUT_DIR, 'monthly_checkpoints')

TARGET_STATES = []  
TEST_DAY = None  

os.makedirs(INTERMEDIATE_DIR, exist_ok=True)

# ==========================================
# CORE WORKER FUNCTION
# ==========================================
#def process_single_month(ym, files, out_path, wrk_dc_ids, wrk_lat_idxs, wrk_lon_idxs):
#def process_single_month(ym, files, out_path, wrk_dc_ids, wrk_lat_idxs, wrk_lon_idxs):
def process_single_month(ym, files, out_path, wrk_dc_ids, wrk_lat_idxs, wrk_lon_idxs, lat_dim_name, lon_dim_name):
    if os.path.exists(out_path):
        print(f"  [SKIP] Month {ym} already complete.")
        return

    print(f"  -> Starting month {ym} ({len(files)} files)")
    partial_path = out_path.replace('_extracted.json', '_partial.json')
    month_results = {dc: {ym: {}} for dc in wrk_dc_ids}
   # print(month_results.keys())
    processed_files = set()
    #print(processed_files[1])
    
    if os.path.exists(partial_path):
        # try:
        #print(partial_path)
        with open(partial_path, 'r') as jf:
            saved_state = json.load(jf)
         #   print(saved_state)
            month_results = saved_state['data']
          #  print(month_results)
            processed_files = set(saved_state['processed_files'])
         #   print(processed_files)
        # except json.JSONDecodeError:
        #     pass 

    idx_lat = xr.DataArray(wrk_lat_idxs, dims=['station'])
    idx_lon = xr.DataArray(wrk_lon_idxs, dims=['station'])

    error_count = 0
    # for i, f in tqdm.tqdm(enumerate(files)):
    #     if f in processed_files: continue
    #     # try:
    #     basename = os.path.basename(f)
    #     day = basename.split('.')[1][1:]
        
    #     with xr.open_dataset(f, engine='netcdf4') as ds:
    #         # ---------------------------------------------------------
    #         # THE "LASER" METHOD: Extracts ONLY the 1400 points directly from disk
    #         # ---------------------------------------------------------
    #         ds_pts = ds.isel({lat_dim_name: idx_lat, lon_dim_name: idx_lon})
            
    #         # Load the tiny extracted points into memory
    #         t_vals = ds_pts['Tair'].values
    #         q_vals = ds_pts['Qair'].values
    #         p_vals = ds_pts['PSurf'].values
    #         r_vals = ds_pts['Rainf'].values
    #         wn_vals = ds_pts['Wind_N'].values
    #         we_vals = ds_pts['Wind_E'].values
            
    #         # Check if 2D (time, station) or 1D (station)
    #         if t_vals.ndim == 1:
    #             t_vals = t_vals[np.newaxis, :]
    #             q_vals = q_vals[np.newaxis, :]
    #             p_vals = p_vals[np.newaxis, :]
    #             r_vals = r_vals[np.newaxis, :]
    #             wn_vals = wn_vals[np.newaxis, :]
    #             we_vals = we_vals[np.newaxis, :]
            
    #         for idx, dc_name in enumerate(wrk_dc_ids):
    #             if day not in month_results[dc_name][ym]:
    #                 month_results[dc_name][ym][day] = {
    #                     'tair': [], 'qair': [], 'psurf': [],
    #                     'rainf': [], 'wind_n': [], 'wind_e': []
    #                 }
                
    #             # Convert float32 to python floats and append all 24 hours
    #             month_results[dc_name][ym][day]['tair'].extend(t_vals[:, idx].astype(float).tolist())
    #             month_results[dc_name][ym][day]['qair'].extend(q_vals[:, idx].astype(float).tolist())
    #             month_results[dc_name][ym][day]['psurf'].extend(p_vals[:, idx].astype(float).tolist())
    #             month_results[dc_name][ym][day]['rainf'].extend(r_vals[:, idx].astype(float).tolist())
    #             month_results[dc_name][ym][day]['wind_n'].extend(wn_vals[:, idx].astype(float).tolist())
    #             month_results[dc_name][ym][day]['wind_e'].extend(we_vals[:, idx].astype(float).tolist())
        
    #     processed_files.add(f)
        
    #     # except Exception as e:
    #     #     if error_count == 0: # Print only the first error so it doesn't spam your logs
    #     #         print(f"  [ERROR] Failed on {f}. Reason: {e}")
    #     #     error_count += 1

    #        # Force Python to dump memory every 10 files
    #     if (i + 1) % 10 == 0:
    #         gc.collect()
            
    #     if (i + 1) % 100 == 0:
    #         temp_partial = partial_path + ".tmp"
    #         with open(temp_partial, 'w') as jf:
    #             json.dump({'data': month_results, 'processed_files': list(processed_files)}, jf)
    #         os.rename(temp_partial, partial_path)
            
    # temp_path = out_path + ".tmp"
    # with open(temp_path, 'w') as jf:
    #     json.dump(month_results, jf)
    # os.rename(temp_path, out_path) 
    # if os.path.exists(partial_path): os.remove(partial_path)
        
    # print(f"  <- Finished {ym}. Errors: {error_count}")
    for i, f in tqdm.tqdm(enumerate(files)):
        if f in processed_files: continue
        # try:
        basename = os.path.basename(f)
       # print(basename)
        day = basename.split('.')[1][1:]
        print(day)
        with nc.Dataset(f, 'r') as root:
            root.set_auto_mask(False) 
            
            extracted = {}
            variables_to_pull = ['Tair'] #, 'Qair', 'PSurf', 'Rainf', 'Wind_N', 'Wind_E']
            
            # ---------------------------------------------------------
            # MEMORY FIX: Load, extract, and DELETE one variable at a time!
            # ---------------------------------------------------------
            for var_name in variables_to_pull:
                grid = root.variables[var_name][:]
                #print(grid)
                if grid.ndim == 3:
                    vals = grid[:, wrk_lat_idxs, wrk_lon_idxs]
                else:
                    vals = grid[wrk_lat_idxs, wrk_lon_idxs][np.newaxis, :]
                    
                extracted[var_name] = vals
                
                # Dump the massive grid from memory IMMEDIATELY!
                del grid 
            
            # Now append the tiny extracted points to our results
            for idx, dc_name in tqdm.tqdm(enumerate(wrk_dc_ids)):
                print(idx, dc_name)
                if day not in month_results[dc_name][ym]:
                    month_results[dc_name][ym][day] = {
                        'tair': [], 'qair': [], 'psurf': [],
                        'rainf': [], 'wind_n': [], 'wind_e': []
                    }

                #print(day)
                month_results[dc_name][ym][day]['tair'].extend(extracted['Tair'][:, idx].tolist())
                # month_results[dc_name][ym][day]['qair'].extend(extracted['Qair'][:, idx].tolist())
                # month_results[dc_name][ym][day]['psurf'].extend(extracted['PSurf'][:, idx].tolist())
                # month_results[dc_name][ym][day]['rainf'].extend(extracted['Rainf'][:, idx].tolist())
                # month_results[dc_name][ym][day]['wind_n'].extend(extracted['Wind_N'][:, idx].tolist())
                # month_results[dc_name][ym][day]['wind_e'].extend(extracted['Wind_E'][:, idx].tolist())
        
        processed_files.add(f)
        
        # except Exception as e:
        #     if error_count == 0: 
        #         print(f"  [ERROR] Failed on {f}. Reason: {e}")
        #     error_count += 1

        # Force Python to empty the trash
        gc.collect()
            
        if (i + 1) % 100 == 0:
            temp_partial = partial_path + ".tmp"
            with open(temp_partial, 'w') as jf:
                json.dump({'data': month_results, 'processed_files': list(processed_files)}, jf)
            os.rename(temp_partial, partial_path)
            
    temp_path = out_path + ".tmp"
    with open(temp_path, 'w') as jf:
        json.dump(month_results, jf)
    os.rename(temp_path, out_path) 
    if os.path.exists(partial_path): os.remove(partial_path)
        
    print(f"  <- Finished {ym}. Errors: {error_count}")




# ==========================================
# MAIN EXECUTION
# ==========================================
if __name__ == '__main__':

    # Print SLURM Job info
    job_id = os.environ.get('SLURM_ARRAY_JOB_ID', 'Local')
    task_id = os.environ.get('SLURM_ARRAY_TASK_ID', 'Run')
    cpus_allocated = os.environ.get('SLURM_CPUS_PER_TASK', '1')

    print(f"==========================================")
    print(f"SLURM Job ID   : {job_id}_{task_id}")
    print(f"Allocated CPUs : {cpus_allocated}")
    print(f"==========================================")


    parser = argparse.ArgumentParser()
    parser.add_argument('--start', type=int, default=0, help='Start index for months list')
    parser.add_argument('--end', type=int, default=None, help='End index for months list')
    parser.add_argument('--merge', action='store_true', help='Run the final merge step')
    args = parser.parse_args()

    # 1. Gather Coordinates
    df_dc = pd.read_csv(DATACENTER_CSV)
    if TARGET_STATES:
        df_dc = df_dc[df_dc['state_abb'].isin(TARGET_STATES)].copy()

    dc_ids = df_dc['id'].astype(str).tolist()
    dc_states = df_dc['state_abb'].tolist()
    dc_lats = df_dc['lat'].tolist()
    dc_lons = df_dc['lon'].tolist()

    for state in set(dc_states):
        os.makedirs(os.path.join(OUTPUT_DIR, state), exist_ok=True)

    # ---------------------------------------------------------
    # IF MERGE FLAG IS PASSED, ONLY RUN THE MERGE AND EXIT
    # ---------------------------------------------------------
    if args.merge:
        print("\n🧩 Merging results into final Datacenter JSONs...")
        master_data = {dc: {} for dc in dc_ids}
        completed_files = glob.glob(os.path.join(INTERMEDIATE_DIR, '*_extracted.json'))
        
        for c_file in completed_files:
            with open(c_file, 'r') as jf:
                month_data = json.load(jf)
                for dc in dc_ids:
                    if dc in month_data:
                        master_data[dc].update(month_data[dc])

        for dc, state in zip(dc_ids, dc_states):
            final_file = os.path.join(OUTPUT_DIR, state, f"{dc}_allyears.json")
            with open(final_file, 'w') as jf:
                json.dump({dc: master_data[dc]}, jf)
        
        print(f"\n✅ Extraction and Merge complete! Check {OUTPUT_DIR}")
        exit()

    # # ---------------------------------------------------------
    # # NORMAL PROCESSING (ARRAY JOB)
    # # ---------------------------------------------------------
    # nldas_files = glob.glob(os.path.join(NLDAS_DIR, '*', '*.nc'))
    
    # files_by_month = defaultdict(list)
    # for f in nldas_files:
    #     try:
    #         basename = os.path.basename(f)
    #         day_str = basename.split('.')[1][1:]
    #         if TEST_DAY and day_str != TEST_DAY: continue
    #         files_by_month[day_str[:6]].append(f)
    #     except IndexError:
    #         continue

    # # Sort the months so every array job sees the exact same list order
    # all_months = sorted(list(files_by_month.keys()))
    
    # # Slice the list for this specific array job
    # end_idx = args.end if args.end else len(all_months)
    # months_to_process = all_months[args.start:end_idx]

    # if not months_to_process:
    #     print("No months to process for these indices. Exiting.")
    #     exit()

    # print(f"Pre-computing indices... Array job will process {len(months_to_process)} months.")
    # with xr.open_dataset(nldas_files[0], engine='netcdf4') as ds_ref:
    #     lat_var = 'lat' if 'lat' in ds_ref.coords else 'latitude'
    #     lon_var = 'lon' if 'lon' in ds_ref.coords else 'longitude'
    #     grid_lats = ds_ref[lat_var].values
    #     grid_lons = ds_ref[lon_var].values

    # lat_idxs = np.array([int(np.abs(grid_lats - stn_lat).argmin()) for stn_lat in dc_lats])
    # lon_idxs = np.array([int(np.abs(grid_lons - stn_lon).argmin()) for stn_lon in dc_lons])

    # # Run loop sequentially for the chunk
    # for ym in months_to_process:
    #     out_file = os.path.join(INTERMEDIATE_DIR, f"{ym}_extracted.json")
    #     process_single_month(ym, files_by_month[ym], out_file, dc_ids, lat_idxs, lon_idxs)

    # print("Array chunk complete!")

    # ---------------------------------------------------------
    # NORMAL PROCESSING (ARRAY JOB) - OPTIMIZED FOR HPC
    # ---------------------------------------------------------
    
    # FAST WAY: List only the month directories (instant), not the 250,000 files
    all_months = sorted([d for d in os.listdir(NLDAS_DIR) if d.isdigit() and len(d) == 6])
    
    # Slice the list for this specific array job
    end_idx = args.end if args.end else len(all_months)
    months_to_process = all_months[args.start:end_idx]

    if not months_to_process:
        print("No months to process for these indices. Exiting.")
        exit()

    print(f"Pre-computing indices... Array job will process {len(months_to_process)} months.")
    
    # Get a reference file from the first month we are processing to build lat/lon indices
    ref_files = glob.glob(os.path.join(NLDAS_DIR, months_to_process[0], '*.nc'))
    if not ref_files:
        raise FileNotFoundError(f"No .nc files found in {months_to_process[0]}")
        
    with xr.open_dataset(ref_files[0], engine='netcdf4') as ds_ref:
        lat_var = 'lat' if 'lat' in ds_ref.coords else 'latitude'
        lon_var = 'lon' if 'lon' in ds_ref.coords else 'longitude'
        grid_lats = ds_ref[lat_var].values
        grid_lons = ds_ref[lon_var].values

    lat_idxs = np.array([int(np.abs(grid_lats - stn_lat).argmin()) for stn_lat in dc_lats])
    lon_idxs = np.array([int(np.abs(grid_lons - stn_lon).argmin()) for stn_lon in dc_lons])

    # Run loop sequentially for the chunk
    for ym in months_to_process:
        # Glob ONLY the files for this specific month (~720 files, very fast)
        month_files = sorted(glob.glob(os.path.join(NLDAS_DIR, ym, '*.nc')))
        
        if TEST_DAY:
            month_files = [f for f in month_files if f.split('.')[1][1:9] == TEST_DAY]
            
        # out_file = os.path.join(INTERMEDIATE_DIR, f"{ym}_extracted.json")
        # process_single_month(ym, month_files, out_file, dc_ids, lat_idxs, lon_idxs)
        out_file = os.path.join(INTERMEDIATE_DIR, f"{ym}_extracted.json")
        process_single_month(ym, month_files, out_file, dc_ids, lat_idxs, lon_idxs, lat_var, lon_var)

    print("Array chunk complete!")