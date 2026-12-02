# '''


# '''

# # import xarray as xr
# # import pandas as pd
# # import numpy as np
# # import matplotlib
# # matplotlib.use('Agg') # Crucial for running on NCCS Discover without a display
# # import matplotlib.pyplot as plt
# # import matplotlib.patches as patches
# # import matplotlib.dates as mdates
# # from matplotlib.ticker import FuncFormatter
# # from matplotlib.gridspec import GridSpec
# # from matplotlib.backends.backend_pdf import PdfPages
# # import warnings
# # import os
# # warnings.filterwarnings('ignore')

# # # ==========================================
# # # 0. CACHE & HELPERS
# # # ==========================================
# # SEASONAL_BG_CACHE = {}

# # def get_precomputed_ashrae_background(nc_path, target_date_str):
# #     target_date = pd.to_datetime(target_date_str)
# #     season_code = 'DJF' if target_date.month in [12, 1, 2] else 'MAM' if target_date.month in [3, 4, 5] else 'JJA' if target_date.month in [6, 7, 8] else 'SON'
# #     cache_key = (nc_path, season_code)

# #     if cache_key not in SEASONAL_BG_CACHE:
# #         print(f"    -> [Cache Miss] Pre-computing {season_code} ASHRAE background (Runs ONLY ONCE per state/season!)")
# #         with xr.open_dataset(nc_path) as ds:
# #             ds_season = ds.isel(time=(ds['time'].dt.season == season_code))
# #             day_t = ds_season['DayTime_Avg_Tair'].values.flatten()
# #             day_q = ds_season['DayTime_Avg_Qair'].values.flatten()
# #             day_p = ds_season['DayTime_Avg_PSurf'].values.flatten()
# #             night_t = ds_season['NightTime_Avg_Tair'].values.flatten()
# #             night_q = ds_season['NightTime_Avg_Qair'].values.flatten()
# #             night_p = ds_season['NightTime_Avg_PSurf'].values.flatten()
        
# #         day_rh = calc_rh(day_t, day_q, day_p)
# #         night_rh = calc_rh(night_t, night_q, night_p)
        
# #         d_valid = np.isfinite(day_t) & np.isfinite(day_rh)
# #         n_valid = np.isfinite(night_t) & np.isfinite(night_rh)
        
# #         bins, rng = [50, 50], [[-15, 50], [0, 100]]
# #         day_H, xedges, yedges = np.histogram2d(day_t[d_valid], day_rh[d_valid], bins=bins, range=rng)
# #         night_H, _, _ = np.histogram2d(night_t[n_valid], night_rh[n_valid], bins=bins, range=rng)
        
# #         SEASONAL_BG_CACHE[cache_key] = {'day_H': day_H, 'night_H': night_H, 'xedges': xedges, 'yedges': yedges}
        
# #     return SEASONAL_BG_CACHE[cache_key]

# # def calc_sat_vapor_pressure(t_celsius): return 611.2 * np.exp((17.67 * t_celsius) / (t_celsius + 243.5))
# # def calc_rh(t_air, q_air, p_surf):
# #     w = q_air / (1.0 - q_air)
# #     e = (w * p_surf) / (0.622 + w)
# #     return np.clip((e / calc_sat_vapor_pressure(t_air)) * 100.0, 0, 100)

# # def get_ashrae_bounds(t_min, t_max, rh_min, rh_max, dp_min, dp_max):
# #     t_grid = np.linspace(t_min, t_max, 200)
# #     vp_sat_grid = calc_sat_vapor_pressure(t_grid)
# #     return t_grid, np.maximum(rh_min, (calc_sat_vapor_pressure(dp_min)/vp_sat_grid)*100), np.minimum(rh_max, (calc_sat_vapor_pressure(dp_max)/vp_sat_grid)*100)

# # def get_max_enthalpy(t_max, dp_max):
# #     vp = calc_sat_vapor_pressure(dp_max)
# #     w = 0.622 * vp / (101325 - vp)
# #     return 1.006 * t_max + w * (2501 + 1.86 * t_max)

# # ASHRAE_CLASSES = [
# #     {'name': 'A4', 't': (5, 45), 'rh': (8, 90), 'dp': (-12, 24), 'color': 'lightgreen', 'alpha': 0.05},
# #     {'name': 'A3', 't': (5, 40), 'rh': (8, 85), 'dp': (-12, 24), 'color': 'limegreen', 'alpha': 0.05},
# #     {'name': 'A2', 't': (10, 35), 'rh': (8, 80), 'dp': (-12, 21), 'color': 'forestgreen', 'alpha': 0.05},
# #     {'name': 'A1', 't': (15, 32), 'rh': (8, 80), 'dp': (-12, 17), 'color': 'darkgreen', 'alpha': 0.05}
# # ]

# # # ==========================================
# # # 1. STATS COMPUTATION
# # # ==========================================
# # def compute_threshold_stats(daily_path, hourly_path, thresh_path, target_date_str, dc_lat, dc_lon):
# #     target_date = pd.to_datetime(target_date_str)
# #     start_date = target_date - pd.Timedelta(days=14)
    
# #     # We need hourly data through the END of the target date to get "Day Of" stats
# #     end_date_full = target_date + pd.Timedelta(hours=23) 
    
# #     ds_hourly = xr.open_dataset(hourly_path)
# #     ds_thresh = xr.open_dataset(thresh_path)
    
# #     # Load all hourly data needed
# #     hourly_data = ds_hourly.sel(lat=dc_lat, lon=dc_lon, method='nearest').sel(time=slice(start_date, end_date_full)).load()
    
# #     # Get 14-day history prior to target day for the crossing stats
# #     history_data = hourly_data.sel(time=slice(start_date, target_date - pd.Timedelta(hours=1)))
# #     enth_history = history_data.enthalpy.values
    
# #     month_str = target_date.strftime('%Y-%m')

# #     ## we need thresholds for 98, 99.6, 0.4, 2:
# #     monthly_thresh_warm = ds_thresh.sel(lat=dc_lat, lon=dc_lon, quantile=0.98, method='nearest').sel(time=month_str).mean(dim='time')
# #     #monthly_thresh_99 = ds_thresh.sel(lat=dc_lat, lon=dc_lon, quantile=0.99, method='nearest').sel(time=month_str).mean(dim='time')

# #     monthly_thresh_cold = ds_thresh.sel(lat=dc_lat, lon=dc_lon, quantile=0.2, method='nearest').sel(time=month_str).mean(dim='time')
# #     #monthly_thresh_2 = ds_thresh.sel(lat=dc_lat, lon=dc_lon, quantile=0.2, method='nearest').sel(time=month_str).mean(dim='time')

# #     #######

# #     day_t = float(monthly_thresh.DayTime_Avg_enthalpy_thresholds.values)
# #     night_t = float(monthly_thresh.NightTime_Avg_enthalpy_thresholds.values)
    
# #     stats = {'day_val': day_t, 'night_val': night_t, 'day_hours': 0, 'day_cross': 0, 'night_hours': 0, 'night_cross': 0, 'day_max_sustained': 0, 'night_max_sustained': 0}
    
# #     # 1. Calculate 14-Day Event Crossings & Sustained Hours
# #     if len(enth_history) > 0:
# #         enth_diff = np.diff(enth_history)
# #         stats['max_hourly_jump'] = float(np.max(enth_diff)) if len(enth_diff) > 0 else 0.0
# #         for thresh, prefix in [(day_t, 'day'), (night_t, 'night')]:
# #             above = (enth_history > thresh).astype(int)
# #             stats[f'{prefix}_hours'] = int(np.sum(above))
            
# #             # Count distinct crossings
# #             crossings = np.sum(np.diff(above) == 1)
# #             if above[0] == 1: crossings += 1 
# #             stats[f'{prefix}_cross'] = int(crossings)
            
# #             # Find the max sustained hours (longest continuous streak of 1s)
# #             padded = np.pad(above, (1, 1), mode='constant')
# #             starts = np.where(np.diff(padded) == 1)[0]
# #             ends = np.where(np.diff(padded) == -1)[0]
# #             lengths = ends - starts
# #             stats[f'{prefix}_max_sustained'] = int(np.max(lengths)) if len(lengths) > 0 else 0

# #     # 2. Hourly Surges (Max - Min Enthalpy)
# #     # -----------------------------------------------------
# #     # Day Before: target_date minus 1 day
# #     day_before_start = target_date - pd.Timedelta(days=1)
# #     day_before_end = target_date - pd.Timedelta(hours=1)
# #     enth_day_before = hourly_data.sel(time=slice(day_before_start, day_before_end)).enthalpy.values
    
# #     if len(enth_day_before) > 0:
# #         stats['surge_day_before'] = float(np.max(enth_day_before) - np.min(enth_day_before))
# #     else:
# #         stats['surge_day_before'] = 0.0
        
# #     # Day Of: target_date 00:00 to 23:00 today
# #     day_of_end = target_date + pd.Timedelta(hours=23)
# #     enth_day_of = hourly_data.sel(time=slice(target_date, day_of_end)).enthalpy.values
    
# #     if len(enth_day_of) > 0:
# #         stats['surge_day_of'] = float(np.max(enth_day_of) - np.min(enth_day_of))
# #     else:
# #         stats['surge_day_of'] = 0.0
            
# #     ds_hourly.close(); ds_thresh.close()
# #     return stats

# # # ==========================================
# # # 2. PLOTTING FUNCTIONS (INDIVIDUAL & SUMMARY)
# # # ==========================================
# # def plot_datacenter_heat_map_tx(ax, target_date, df, ds_path, dc_id=None, is_summary=False, dc_list=None):
# #     target_dc = df[df['id'] == dc_id] if not is_summary else df[df['id'] == dc_list[0]]
# #     if target_dc.empty: return
        
# #     state_abb = target_dc['state_abb'].values[0]
# #     state_dcs = df[df['state_abb'] == state_abb]
# #     aws_operators = ['Amazon Web Services', 'AWS', 'Amazon']
# #     aws_dcs = state_dcs[state_dcs['operator'].isin(aws_operators)]
# #     non_aws_dcs = state_dcs[~state_dcs['operator'].isin(aws_operators)]

# #     ds = xr.open_dataset(ds_path)
# #     try: day_temp = ds.sel(time=target_date)['DayTime_Avg_Tair']
# #     except KeyError: ds.close(); return

# #     title = f"Heat Analysis ({target_date})" if not is_summary else f"Regional Heat Map - ALL DCs ({target_date})"
# #     ax.set_title(title, fontsize=12, fontweight='bold')

# #     temp_plot = ax.pcolormesh(ds.lon, ds.lat, day_temp, cmap='YlOrRd', shading='auto', alpha=0.85)
# #     cbar = plt.colorbar(temp_plot, ax=ax, fraction=0.046, pad=0.04)
# #     cbar.set_label('Avg Daytime Temp (°C)', fontsize=10)

# #     ax.scatter(non_aws_dcs['lon'], non_aws_dcs['lat'], c='grey', s=20, alpha=0.7, edgecolor='whitesmoke', linewidth=0.5, zorder=3)
# #     ax.scatter(aws_dcs['lon'], aws_dcs['lat'], c='black', s=40, marker='^', edgecolor='white', linewidth=0.8, zorder=4)

# #     # if not is_summary and dc_id:
# #     #     t_lat, t_lon = target_dc['lat'].values[0], target_dc['lon'].values[0]
# #     #     ax.add_patch(patches.Rectangle((t_lon - 0.04), t_lat - 0.04, 0.08, 0.08, linewidth=2.5, edgecolor='purple', facecolor='none', zorder=6))

# #     if not is_summary and dc_id:
# #         t_lat, t_lon = target_dc['lat'].values[0], target_dc['lon'].values[0]
# #         # Fixed parentheses: (t_lon - 0.04, t_lat - 0.04) are now grouped together as a tuple
# #         ax.add_patch(patches.Rectangle((t_lon - 0.04, t_lat - 0.04), 0.08, 0.08, linewidth=2.5, edgecolor='purple', facecolor='none', zorder=6))

# #     def format_lon(x, pos): return f"{abs(x):g}°W" if x < 0 else f"{x:g}°E"
# #     def format_lat(x, pos): return f"{x:g}°N" if x > 0 else f"{abs(x):g}°S"
# #     ax.xaxis.set_major_formatter(FuncFormatter(format_lon))
# #     ax.yaxis.set_major_formatter(FuncFormatter(format_lat))
# #     ax.tick_params(axis='both', labelsize=8)
# #     ax.set_xlim(ds.lon.min().values, ds.lon.max().values)
# #     ax.set_ylim(ds.lat.min().values, ds.lat.max().values)
# #     ax.grid(True, linestyle=':', color='black', alpha=0.3, zorder=1)
# #     ds.close()

# # def plot_failure_event_with_baselines(axes, ds_path, thresh_path, target_date_str, df, dc_id=None, is_summary=False, dc_list=None):
# #     ax1, ax2, ax3 = axes
# #     target_date = pd.to_datetime(target_date_str)
# #     start_date = target_date - pd.Timedelta(days=14)
# #     end_date = target_date + pd.Timedelta(days=3)
# #     month_str = target_date.strftime('%Y-%m')

# #     ds = xr.open_dataset(ds_path)
# #     ds_thresh = xr.open_dataset(thresh_path)

# #     if is_summary:
# #         dc_infos = df[df['id'].isin(dc_list)]
# #         lats, lons = xr.DataArray(dc_infos['lat'].values, dims='points'), xr.DataArray(dc_infos['lon'].values, dims='points')
# #         event_data = ds.sel(lat=lats, lon=lons, method='nearest').sel(time=slice(start_date, end_date))
# #         m_data = event_data.mean(dim='points')
# #         s_data = event_data.std(dim='points')
# #         times = m_data.time.values
# #     else:
# #         dc_lat, dc_lon = df[df['id'] == dc_id]['lat'].values[0], df[df['id'] == dc_id]['lon'].values[0]
# #         event_data = ds.sel(lat=dc_lat, lon=dc_lon, method='nearest').sel(time=slice(start_date, end_date))
# #         m_data = event_data # For single point, mean is just the data
# #         times = event_data.time.values
# #         monthly_thresh = ds_thresh.sel(lat=dc_lat, lon=dc_lon, quantile=0.90, method='nearest').sel(time=month_str).mean(dim='time')

# #     # CREATE DAYTIME SHIFT
# #     day_times = times + pd.Timedelta(hours=12)

# #     # 1. Temp
# #     ax1.plot(day_times, m_data.DayTime_Avg_Tair, label='Day Avg', color='darkorange', linewidth=2)
# #     ax1.plot(times, m_data.NightTime_Avg_Tair, label='Night Avg', color='purple', linewidth=2)
    
# #     if is_summary:
# #         # UPDATED: alpha=0.5
# #         ax1.fill_between(day_times, m_data.DayTime_Avg_Tair - s_data.DayTime_Avg_Tair, m_data.DayTime_Avg_Tair + s_data.DayTime_Avg_Tair, color='darkorange', alpha=0.5)
# #         ax1.fill_between(times, m_data.NightTime_Avg_Tair - s_data.NightTime_Avg_Tair, m_data.NightTime_Avg_Tair + s_data.NightTime_Avg_Tair, color='purple', alpha=0.5)
# #     else:
# #         ax1.plot(day_times, event_data.DayTime_Tair_max, label='Day Max', color='firebrick', linestyle='--', alpha=0.5)
# #         ax1.plot(times, event_data.NightTime_Tair_max, label='Night Max', color='indigo', linestyle='--', alpha=0.5)
    
# #     ax1.set_ylabel('Temp (°C)', fontsize=9)
# #     ax1.set_title('Daily Build-up (14 Days Prior)' if not is_summary else 'Statewide Daily Build-up (Mean ± 1 SD)', fontsize=12, fontweight='bold')
# #     ax1.legend(loc='upper left', ncol=2 if not is_summary else 1, fontsize=7)
# #     ax1.set_ylim(10, 50); ax1.grid(True, alpha=0.3)

# #     # 2. Enthalpy
# #     ax2.plot(day_times, m_data.DayTime_Avg_enthalpy, color='darkorange', linewidth=2, label='Day Enthalpy')
# #     ax2.plot(times, m_data.NightTime_Avg_enthalpy, color='purple', linewidth=2, label='Night Enthalpy')
    
# #     if is_summary:
# #         # UPDATED: alpha=0.5
# #         ax2.fill_between(day_times, m_data.DayTime_Avg_enthalpy - s_data.DayTime_Avg_enthalpy, m_data.DayTime_Avg_enthalpy + s_data.DayTime_Avg_enthalpy, color='darkorange', alpha=0.5)
# #         ax2.fill_between(times, m_data.NightTime_Avg_enthalpy - s_data.NightTime_Avg_enthalpy, m_data.NightTime_Avg_enthalpy + s_data.NightTime_Avg_enthalpy, color='purple', alpha=0.5)
        
# #         monthly_t_all = ds_thresh.sel(lat=lats, lon=lons, method='nearest').sel(time=month_str).mean(dim='time')
# #         d_c, n_c = {0.90: 'darkorange', 0.95: 'orangered', 0.99: 'red'}, {0.90: 'mediumpurple', 0.95: 'blueviolet', 0.99: 'indigo'}
        
# #         for q in [0.90, 0.95, 0.99]:
# #             try:
# #                 q_d = monthly_t_all.sel(quantile=q)
# #                 d_m, d_s = q_d.DayTime_Avg_enthalpy_thresholds.mean(dim='points').values, q_d.DayTime_Avg_enthalpy_thresholds.std(dim='points').values
# #                 n_m, n_s = q_d.NightTime_Avg_enthalpy_thresholds.mean(dim='points').values, q_d.NightTime_Avg_enthalpy_thresholds.std(dim='points').values
                
# #                 # Added labels for 90th, 95th, and 99th percentiles
# #                 ax2.axhline(d_m, color=d_c[q], linestyle='-.', alpha=0.7, label=f'{int(q*100)}th Pct (Day)')
# #                 ax2.axhspan(d_m - d_s, d_m + d_s, color=d_c[q], alpha=0.15)
# #                 ax2.axhline(n_m, color=n_c[q], linestyle='-.', alpha=0.7, label=f'{int(q*100)}th Pct (Night)')
# #                 ax2.axhspan(n_m - n_s, n_m + n_s, color=n_c[q], alpha=0.15)
# #             except: pass
            
# #     else:
# #         ax2.axhline(monthly_thresh.DayTime_Avg_enthalpy_thresholds.values, color='firebrick', linestyle='-.', linewidth=1.5, label='90th Pct (Day)')
# #         ax2.axhline(monthly_thresh.NightTime_Avg_enthalpy_thresholds.values, color='indigo', linestyle='-.', linewidth=1.5, label='90th Pct (Night)')
        
# #     # Moved ASHRAE out of the 'if' block so it plots for everyone, and added labels
# #     for ac in ASHRAE_CLASSES:
# #         h_max = get_max_enthalpy(ac['t'][1], ac['dp'][1])
# #         ax2.axhline(h_max, color=ac['color'], linestyle=':', linewidth=1.5, label=f"ASHRAE {ac['name']} Max")
# #         # Removed the ax2.text() line because the legend handles it now!
        
# #     ax2.set_ylabel('Enthalpy (kJ/kg)', fontsize=9)
    
# #     # Increased to 4 columns and dropped font size to 6 so it fits cleanly
# #     ax2.legend(loc='upper left', ncol=4, fontsize=6)
    
# #     ax2.set_ylim(20, 95)
# #     ax2.grid(True, alpha=0.3)

# #     # 3. Humidity
# #     ax3.plot(day_times, m_data.DayTime_Avg_Qair, color='darkorange', linewidth=2)
# #     ax3.plot(times, m_data.NightTime_Avg_Qair, color='purple', linewidth=2)
    
# #     if is_summary:
# #         # UPDATED: alpha=0.5
# #         ax3.fill_between(day_times, m_data.DayTime_Avg_Qair - s_data.DayTime_Avg_Qair, m_data.DayTime_Avg_Qair + s_data.DayTime_Avg_Qair, color='darkorange', alpha=0.5)
# #         ax3.fill_between(times, m_data.NightTime_Avg_Qair - s_data.NightTime_Avg_Qair, m_data.NightTime_Avg_Qair + s_data.NightTime_Avg_Qair, color='purple', alpha=0.5)
        
# #     ax3.set_ylabel('Qair (kg/kg)', fontsize=9)
# #     ax3.set_ylim(0.005, 0.02) 
# #     ax3.grid(True, alpha=0.3)

# #     for ax in axes: 
# #         ax.axvspan(target_date, target_date + pd.Timedelta(days=1), color='red', alpha=0.15)
        
# #     ax3.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
# #     ds.close(); ds_thresh.close()

# # def plot_hourly_failure_event(axes, hourly_path, thresh_path, target_date_str, df, dc_id=None, is_summary=False, dc_list=None):
# #     ax1, ax2, ax3 = axes
# #     target_date = pd.to_datetime(target_date_str)
# #     start_date = target_date - pd.Timedelta(days=14)
# #     end_date = target_date + pd.Timedelta(days=3)
# #     month_str = target_date.strftime('%Y-%m')

# #     ds_hourly, ds_thresh = xr.open_dataset(hourly_path), xr.open_dataset(thresh_path)

# #     if is_summary:
# #         dc_infos = df[df['id'].isin(dc_list)]
# #         lats, lons = xr.DataArray(dc_infos['lat'].values, dims='points'), xr.DataArray(dc_infos['lon'].values, dims='points')
# #         event_data = ds_hourly.sel(lat=lats, lon=lons, method='nearest').sel(time=slice(start_date, end_date)).load()
# #         m_data, s_data = event_data.mean(dim='points'), event_data.std(dim='points')
# #         times = m_data.time.values
# #     else:
# #         dc_lat, dc_lon = df[df['id'] == dc_id]['lat'].values[0], df[df['id'] == dc_id]['lon'].values[0]
# #         event_data = ds_hourly.sel(lat=dc_lat, lon=dc_lon, method='nearest').sel(time=slice(start_date, end_date)).load()
# #         m_data = event_data
# #         times = event_data.time.values
# #         monthly_thresh = ds_thresh.sel(lat=dc_lat, lon=dc_lon, quantile=0.90, method='nearest').sel(time=month_str).mean(dim='time')

# #     lc = 'teal'
    
# #     # 1. Hourly Temp
# #     ax1.plot(times, m_data.Tair_C, color=lc, linewidth=1.5)
# #     # UPDATED: alpha=0.5
# #     if is_summary: ax1.fill_between(times, m_data.Tair_C - s_data.Tair_C, m_data.Tair_C + s_data.Tair_C, color=lc, alpha=0.5)
# #     ax1.set_ylabel('Temp (°C)', fontsize=9)
# #     ax1.set_title('Hourly Fluctuations (14 Days Prior)' if not is_summary else 'Statewide Hourly Build-up (Mean ± 1 SD)', fontsize=12, fontweight='bold')
# #     ax1.set_ylim(10, 50); ax1.grid(True, alpha=0.3)

# #     # 2. Hourly Enthalpy
# #     ax2.plot(times, m_data.enthalpy, color=lc, linewidth=1.5)
# #     if is_summary:
# #         # UPDATED: alpha=0.5
# #         ax2.fill_between(times, m_data.enthalpy - s_data.enthalpy, m_data.enthalpy + s_data.enthalpy, color=lc, alpha=0.5)
# #         monthly_t_all = ds_thresh.sel(lat=lats, lon=lons, method='nearest').sel(time=month_str).mean(dim='time')
# #         d_c, n_c = {0.90: 'darkorange', 0.95: 'orangered', 0.99: 'red'}, {0.90: 'mediumpurple', 0.95: 'blueviolet', 0.99: 'indigo'}
# #         for q in [0.90, 0.95, 0.99]:
# #             try:
# #                 q_d = monthly_t_all.sel(quantile=q)
# #                 d_m, d_s = q_d.DayTime_Avg_enthalpy_thresholds.mean(dim='points').values, q_d.DayTime_Avg_enthalpy_thresholds.std(dim='points').values
# #                 n_m, n_s = q_d.NightTime_Avg_enthalpy_thresholds.mean(dim='points').values, q_d.NightTime_Avg_enthalpy_thresholds.std(dim='points').values
# #                 ax2.axhspan(d_m - d_s, d_m + d_s, color=d_c[q], alpha=0.15)
# #                 ax2.axhline(d_m, color=d_c[q], linestyle='-.', alpha=0.7)
# #                 ax2.axhspan(n_m - n_s, n_m + n_s, color=n_c[q], alpha=0.15)
# #                 ax2.axhline(n_m, color=n_c[q], linestyle='-.', alpha=0.7)
# #             except: pass
# #         for ac in ASHRAE_CLASSES:
# #             h_max = get_max_enthalpy(ac['t'][1], ac['dp'][1])
# #             ax2.axhline(h_max, color=ac['color'], linestyle=':', linewidth=1.5)
# #     else:
# #         ax2.axhline(monthly_thresh.DayTime_Avg_enthalpy_thresholds.values, color='firebrick', linestyle='-.', linewidth=1.5)
# #         ax2.axhline(monthly_thresh.NightTime_Avg_enthalpy_thresholds.values, color='midnightblue', linestyle='-.', linewidth=1.5)
        
# #     ax2.set_ylabel('Enthalpy', fontsize=9); ax2.set_ylim(20, 95); ax2.grid(True, alpha=0.3)

# #     # 3. Hourly Humidity
# #     ax3.plot(times, m_data.Qair, color=lc, linewidth=1.5)
# #     # UPDATED: alpha=0.5
# #     if is_summary: ax3.fill_between(times, m_data.Qair - s_data.Qair, m_data.Qair + s_data.Qair, color=lc, alpha=0.5)
# #     ax3.set_ylabel('Qair', fontsize=9); ax3.set_ylim(0.005, 0.02); ax3.grid(True, alpha=0.3)

# #     for ax in axes: ax.axvspan(target_date, target_date + pd.Timedelta(days=1), color='red', alpha=0.15)
# #     ax3.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
# #     ds_hourly.close(); ds_thresh.close()
            

# # def plot_rh_seasonal_envelope(axes, nc_path, target_date_str, df, dc_id=None, is_summary=False, dc_list=None):
# #     ax1, ax2 = axes
# #     bg_data = get_precomputed_ashrae_background(nc_path, target_date_str)
    
# #     with xr.open_dataset(nc_path) as ds:
# #         if is_summary:
# #             dc_infos = df[df['id'].isin(dc_list)]
# #             lats, lons = xr.DataArray(dc_infos['lat'].values, dims='points'), xr.DataArray(dc_infos['lon'].values, dims='points')
# #             tgt_ds = ds.sel(lat=lats, lon=lons, method='nearest').sel(time=target_date_str)
            
# #             tgt_day_t = tgt_ds['DayTime_Avg_Tair'].values
# #             tgt_day_rh = calc_rh(tgt_day_t, tgt_ds['DayTime_Avg_Qair'].values, tgt_ds['DayTime_Avg_PSurf'].values)
# #             dt_m, dt_s, dr_m, dr_s = np.nanmean(tgt_day_t), np.nanstd(tgt_day_t), np.nanmean(tgt_day_rh), np.nanstd(tgt_day_rh)

# #             tgt_nt_t = tgt_ds['NightTime_Avg_Tair'].values
# #             tgt_nt_rh = calc_rh(tgt_nt_t, tgt_ds['NightTime_Avg_Qair'].values, tgt_ds['NightTime_Avg_PSurf'].values)
# #             nt_m, nt_s, nr_m, nr_s = np.nanmean(tgt_nt_t), np.nanstd(tgt_nt_t), np.nanmean(tgt_nt_rh), np.nanstd(tgt_nt_rh)
# #             found_target = True
# #         else:
# #             dc_info = df[df['id'] == dc_id]
# #             if dc_info.empty: return
# #             try:
# #                 tgt_ds = ds.sel(lat=dc_info['lat'].values[0], lon=dc_info['lon'].values[0], method='nearest').sel(time=target_date_str)
# #                 found_target, tgt_day_t = True, tgt_ds['DayTime_Avg_Tair'].item()
# #                 tgt_day_rh = calc_rh(tgt_day_t, tgt_ds['DayTime_Avg_Qair'].item(), tgt_ds['DayTime_Avg_PSurf'].item())
# #                 tgt_night_t = tgt_ds['NightTime_Avg_Tair'].item()
# #                 tgt_night_rh = calc_rh(tgt_night_t, tgt_ds['NightTime_Avg_Qair'].item(), tgt_ds['NightTime_Avg_PSurf'].item())
# #             except: found_target = False

# #     def format_panel(ax, H, xedges, yedges, title):
# #         H_masked = np.ma.masked_where(H < 1, H)
# #         ax.pcolormesh(xedges, yedges, H_masked.T, cmap='inferno', alpha=0.9, zorder=1, rasterized=True)
# #         for ac in ASHRAE_CLASSES:
# #             t_grid, b_bnd, t_bnd = get_ashrae_bounds(*ac['t'], *ac['rh'], *ac['dp'])
# #             ax.fill_between(t_grid, b_bnd, t_bnd, color=ac['color'], alpha=ac['alpha'], zorder=2)
# #             ax.plot(t_grid, t_bnd, color=ac['color'], linewidth=1, zorder=3)
# #             ax.plot(t_grid, b_bnd, color=ac['color'], linewidth=1, zorder=3)
# #             ax.plot([t_grid[0], t_grid[0]], [b_bnd[0], t_bnd[0]], color=ac['color'], linewidth=1.5, zorder=3)
# #             ax.plot([t_grid[-1], t_grid[-1]], [b_bnd[-1], t_bnd[-1]], color=ac['color'], linewidth=1.5, zorder=3)
# #         ax.set_title(title, fontsize=12, fontweight='bold')
# #         ax.set_xlim(-15, 50); ax.set_ylim(0, 100); ax.grid(alpha=0.3, linestyle='--')
# #         for i, t in enumerate([25, 30, 35, 40]): ax.text(t, 15, f'A{i+1}', color='darkgreen', fontsize=5, fontweight='bold')

# #     format_panel(ax1, bg_data['day_H'], bg_data['xedges'], bg_data['yedges'], "ASHRAE (Daytime)")
# #     ax1.set_xlabel('Temp (°C)', fontsize=9); ax1.set_ylabel('Relative Humidity (%)', fontsize=9)
# #     if found_target: 
# #         if is_summary: ax1.errorbar(dt_m, dr_m, xerr=dt_s, yerr=dr_s, fmt='*', color='#9f00ff', markersize=15, capsize=3, zorder=5)
# #         else: ax1.scatter(tgt_day_t, tgt_day_rh, color='#9f00ff', s=150, marker='*', zorder=5)

# #     format_panel(ax2, bg_data['night_H'], bg_data['xedges'], bg_data['yedges'], "ASHRAE (Nighttime)")
# #     ax2.set_xlabel('Temp (°C)', fontsize=9)
# #     if found_target: 
# #         if is_summary: ax2.errorbar(nt_m, nr_m, xerr=nt_s, yerr=nr_s, fmt='*', color='#9f00ff', markersize=15, capsize=3, zorder=5)
# #         else: ax2.scatter(tgt_night_t, tgt_night_rh, color='#9f00ff', s=150, marker='*', zorder=5)


# # # ==========================================
# # # 3. PDF GENERATION LOGIC 
# # # ==========================================
# # def draw_table(ax_table, stats_input, title, is_summary=False):
# #     if is_summary:
# #         # For the summary, 'stats_input' is a list of all datacenters' stats
# #         def get_ms(key, prefix=""):
# #             vals = [s[key] for s in stats_input if np.isfinite(s[key])]
# #             return f"{prefix}{np.nanmean(vals):.1f} ± {np.nanstd(vals):.1f}" if vals else "N/A"
        
# #         def get_der_ms(num_key, den_key):
# #             vals = [s[num_key]/s[den_key] for s in stats_input if s[den_key] > 0]
# #             return f"{np.nanmean(vals):.1f} ± {np.nanstd(vals):.1f}" if vals else "0.0 ± 0.0"

# #         d_val = get_ms('day_val')
# #         n_val = get_ms('night_val')
# #         d_cross = get_ms('day_cross')
# #         d_hours = get_ms('day_hours')
# #         d_avg = get_der_ms('day_hours', 'day_cross')
# #         d_sust = get_ms('day_max_sustained')
        
# #         n_cross = get_ms('night_cross')
# #         n_hours = get_ms('night_hours')
# #         n_avg = get_der_ms('night_hours', 'night_cross')
# #         n_sust = get_ms('night_max_sustained')
        
# #         s_before = get_ms('surge_day_before', prefix="+")
# #         s_of = get_ms('surge_day_of', prefix="+")
        
# #     else:
# #         # For individual datacenters, 'stats_input' is a single dictionary
# #         stats = stats_input
# #         d_val = f"{stats['day_val']:.1f}" if np.isfinite(stats['day_val']) else "N/A"
# #         n_val = f"{stats['night_val']:.1f}" if np.isfinite(stats['night_val']) else "N/A"
        
# #         d_cross = f"{stats['day_cross']:.0f}"
# #         d_hours = f"{stats['day_hours']:.0f}"
# #         d_avg = f"{stats['day_hours'] / stats['day_cross']:.1f}" if stats['day_cross'] > 0 else "0.0"
# #         d_sust = f"{stats['day_max_sustained']:.1f}"
        
# #         n_cross = f"{stats['night_cross']:.0f}"
# #         n_hours = f"{stats['night_hours']:.0f}"
# #         n_avg = f"{stats['night_hours'] / stats['night_cross']:.1f}" if stats['night_cross'] > 0 else "0.0"
# #         n_sust = f"{stats['night_max_sustained']:.1f}"
        
# #         s_before = f"+{stats['surge_day_before']:.1f}"
# #         s_of = f"+{stats['surge_day_of']:.1f}"

# #     table_data = [
# #         ['Daytime', d_val, d_cross, d_hours, d_avg, d_sust, s_before, s_of],
# #         ['Nighttime', n_val, n_cross, n_hours, n_avg, n_sust, s_before, s_of]
# #     ]
    
# #     col_labels = [
# #         'Period', 'Threshold \n (kJ/kg)', 'Events \n (Crossings)', 'Total Hours \n Exceeded', 
# #         'Avg Hours / \n Event', 'Max Sustained \n Hours (Peak)', 'Day Before \n Range \n (Max-Min)', 'Day Of \n Range \n  (Max-Min)'
# #     ]

# #     ax_table.set_title(title, fontsize=10, fontweight='bold', pad=5)
# #     table = ax_table.table(cellText=table_data, colLabels=col_labels, loc='center', cellLoc='center', bbox=[0, 0, 1, 1])
# #     table.auto_set_font_size(False); table.set_fontsize(6)
    
# #     for (i, j), cell in table.get_celld().items():
# #         if i == 0: 
# #             cell.set_text_props(weight='bold', color='white')
# #             cell.set_facecolor('#4c4c4c')
# #             cell.set_height(0.45) # 45% height for the 3-line header
# #         else: 
# #             cell.set_facecolor('#f2f2f2' if i % 2 == 0 else 'white')
# #             cell.set_height(0.275) # 27.5% height for the data rows


# # def get_file_paths(state_abb):
# #     if state_abb == 'VA':
# #         return ('/discover/nobackup/cmbreen/datacenters/virginia_hourly/va_Daily_DayNight_Summary_CORRECTED.nc',
# #                 '/discover/nobackup/cmbreen/datacenters/virginia_pure_hourly/va_Pure_Hourly_Summary_FIXED.nc',
# #                 '/discover/nobackup/cmbreen/datacenters/virginia_hourly/va_daynight_threshold.nc')
# #     return ('/discover/nobackup/cmbreen/datacenters/texas_hourly/tx_Daily_DayNight_Summary_CORRECTED.nc',
# #             '/discover/nobackup/cmbreen/datacenters/texas_pure_hourly/tx_Pure_Hourly_Summary_FIXED.nc',
# #             '/discover/nobackup/cmbreen/datacenters/texas_hourly/tx_daynight_threshold.nc')

# # def generate_master_panel(pdf, target_date, df, state_abb, dc_id=None, is_summary=False, dc_list=None, all_stats=None):
# #     daily_nc, hourly_nc, thresh_nc = get_file_paths(state_abb)
# #     fig = plt.figure(figsize=(16, 9), dpi=150)
# #     gs = GridSpec(2, 2, figure=fig, width_ratios=[1, 1.2], height_ratios=[1, 1], wspace=0.15, hspace=0.25)
    
# #     if is_summary:
# #         fig.suptitle(f"STATEWIDE SUMMARY DASHBOARD | State: {state_abb} | Target Date: {target_date}", fontsize=18, fontweight='bold', y=0.96)
# #     else:
# #         operator = df[df['id'] == dc_id]['operator'].values[0]
# #         fig.suptitle(f"Datacenter Operations Dashboard | ID: {dc_id} ({operator}) | Target Date: {target_date}", fontsize=18, fontweight='bold', y=0.96)

# #     # 1. Top Left (Map & Table)
# #     gs_left = gs[0, 0].subgridspec(2, 2, height_ratios=[2.5, 1], width_ratios=[0.85, 0.15], hspace=0.4)
# #     ax_map = fig.add_subplot(gs_left[0, 0]); ax_table = fig.add_subplot(gs_left[1, :]); ax_table.axis('off')
    
# #     plot_datacenter_heat_map_tx(ax_map, target_date, df, daily_nc, dc_id=dc_id, is_summary=is_summary, dc_list=dc_list)

# #     if is_summary:
# #         # Calculate mean and standard deviation for the title's surge text
# #         surge_vals = [s['max_hourly_jump'] for s in all_stats if 'max_hourly_jump' in s]
# #         max_surge_m = np.nanmean(surge_vals) if surge_vals else 0.0
# #         max_surge_s = np.nanstd(surge_vals) if surge_vals else 0.0
        
# #         # Pass the entire list of stats (all_stats) and set is_summary=True
# #         title_str = f"Statewide Average - 14-Day Pre-Event Summary (Avg Max Surge: +{max_surge_m:.1f} ± {max_surge_s:.1f} kJ/kg)"
# #         draw_table(ax_table, all_stats, title_str, is_summary=True)
# #     else:
# #         dc_lat, dc_lon = df[df['id'] == dc_id]['lat'].values[0], df[df['id'] == dc_id]['lon'].values[0]
# #         stats = compute_threshold_stats(daily_nc, hourly_nc, thresh_nc, target_date, dc_lat, dc_lon)
# #         max_surge = stats.get('max_hourly_jump', 0.0)
        
# #         # Pass the single dict and set is_summary=False
# #         draw_table(ax_table, stats, f"14-Day Pre-Event Summary (Max Hourly Surge: +{max_surge:.1f} kJ/kg)", is_summary=False)

# #     # 2. Top Right (Daily)
# #     gs_daily = gs[0, 1].subgridspec(3, 1, hspace=0.1)
# #     ax_d1, ax_d2, ax_d3 = fig.add_subplot(gs_daily[0, 0]), fig.add_subplot(gs_daily[1, 0]), fig.add_subplot(gs_daily[2, 0])
# #     plt.setp(ax_d1.get_xticklabels(), visible=False); plt.setp(ax_d2.get_xticklabels(), visible=False)
# #     plot_failure_event_with_baselines([ax_d1, ax_d2, ax_d3], daily_nc, thresh_nc, target_date, df, dc_id, is_summary, dc_list)

# #     # 3. Bottom Left (ASHRAE)
# #     gs_ashrae = gs[1, 0].subgridspec(1, 2, wspace=0.1)
# #     ax_a1, ax_a2 = fig.add_subplot(gs_ashrae[0, 0]), fig.add_subplot(gs_ashrae[0, 1])
# #     plt.setp(ax_a2.get_yticklabels(), visible=False)
# #     plot_rh_seasonal_envelope([ax_a1, ax_a2], daily_nc, target_date, df, dc_id, is_summary, dc_list)

# #     # 4. Bottom Right (Hourly)
# #     gs_hourly = gs[1, 1].subgridspec(3, 1, hspace=0.1)
# #     ax_h1, ax_h2, ax_h3 = fig.add_subplot(gs_hourly[0, 0]), fig.add_subplot(gs_hourly[1, 0]), fig.add_subplot(gs_hourly[2, 0])
# #     plt.setp(ax_h1.get_xticklabels(), visible=False); plt.setp(ax_h2.get_xticklabels(), visible=False)
# #     plot_hourly_failure_event([ax_h1, ax_h2, ax_h3], hourly_nc, thresh_nc, target_date, df, dc_id, is_summary, dc_list)

# #     pdf.savefig(fig, bbox_inches='tight')
# #     plt.close(fig)
# #     return stats if not is_summary else None

# # # ==========================================
# # # 4. MAIN EXECUTION 
# # # ==========================================
# # if __name__ == "__main__":
# #     df = pd.read_csv('~/INNOVATE/im3_open_source_data_center_atlas_v2026.02.09.csv')
    
# #     tx_daily_nc = '/discover/nobackup/cmbreen/datacenters/texas_hourly/tx_Daily_DayNight_Summary_CORRECTED.nc'
# #     with xr.open_dataset(tx_daily_nc) as ds_tx:
# #         tx_min_lat, tx_max_lat = ds_tx.lat.min().item(), ds_tx.lat.max().item()
# #         tx_min_lon, tx_max_lon = ds_tx.lon.min().item(), ds_tx.lon.max().item()
    
# #     tx_df = df[(df['state_abb'] == 'TX') & (df['lat'] >= tx_min_lat) & (df['lat'] <= tx_max_lat) & (df['lon'] >= tx_min_lon) & (df['lon'] <= tx_max_lon)]
# #     tx_ids = tx_df['id'].tolist()
    
# #     aws_ops = ['Amazon Web Services', 'AWS', 'Amazon']
# #     va_ids = df[(df['state_abb'] == 'VA') & (df['operator'].isin(aws_ops))]['id'].tolist()

# #     target_events = [
# #         {"date": "2012-06-29", "state": "VA", "desc": "AWS_us-east-1, "event":"warm"},
# #         {"date": "2023-07-31", "state": "TX", "desc": "First_Major_Peak"},
# #         {"date": "2023-08-10", "state": "TX", "desc": "Summer_2023_Peak"},
# #         {"date": "2023-08-17", "state": "TX", "desc": "Late_Aug_Heatwave_1"},
# #         {"date": "2023-08-24", "state": "TX", "desc": "Late_Aug_Heatwave_2"},
# #         {"date": "2023-09-05", "state": "TX", "desc": "Sept_Heatwave"}, 
# #         {"date": "2025-02-11", "state": "TX", "desc": "Feb_Cold_Snap"}, 
# #         {"date": "2025-02-11", "state": "VA", "desc": "Feb_Cold_Snap"} 
# #     ]

# #     for event in target_events:
# #         event_date, event_state, event_desc = event["date"], event["state"], event["desc"]
# #         dc_list = va_ids if event_state == 'VA' else tx_ids

# #         output_dir = "/discover/nobackup/cmbreen/datacenters/output_pdfs/" 
# #         os.makedirs(output_dir, exist_ok=True) 

# #         output_pdf = f"{output_dir}Datacenter_Panels_{event_state}_{event_date}_{event_desc}.pdf"
# #         print(f"\n{'='*50}\nCreating {output_pdf} ({len(dc_list)} individual pages + 1 Summary)\n{'='*50}")
        
# #         event_stats_list = []
# #         with PdfPages(output_pdf) as pdf:
# #             # 1. Generate Individual Panels
# #             for i, dc_id in enumerate(dc_list):
# #                 print(f"  [{i+1}/{len(dc_list)}] Processing DC {dc_id} on {event_date}...")
# #                 try:
# #                     stats = generate_master_panel(pdf, event_date, df, event_state, dc_id=dc_id, is_summary=False)
# #                     if stats: event_stats_list.append(stats)
# #                 except Exception as e:
# #                     print(f"  -> ERROR plotting DC {dc_id}: {e}")
                    
# #             # 2. Generate Final Statewide Summary Panel
# #             if event_stats_list:
# #                 print(f"  [+] Generating Statewide Summary Panel...")
# #                 generate_master_panel(pdf, event_date, df, event_state, is_summary=True, dc_list=dc_list, all_stats=event_stats_list)

# #         print(f"-> Successfully saved {output_pdf}")


# ''' 

# this one should add the cold snaps and fix the percentiles and the titles but keep everything else the same 

# '''

# # import xarray as xr
# # import pandas as pd
# # import numpy as np
# # import matplotlib
# # matplotlib.use('Agg') # Crucial for running on NCCS Discover without a display
# # import matplotlib.pyplot as plt
# # import matplotlib.patches as patches
# # import matplotlib.dates as mdates
# # from matplotlib.ticker import FuncFormatter
# # from matplotlib.gridspec import GridSpec
# # from matplotlib.backends.backend_pdf import PdfPages
# # import warnings
# # import os
# # warnings.filterwarnings('ignore')

# # # ==========================================
# # # 0. CACHE & HELPERS
# # # ==========================================
# # SEASONAL_BG_CACHE = {}

# # def get_precomputed_ashrae_background(nc_path, target_date_str):
# #     target_date = pd.to_datetime(target_date_str)
# #     season_code = 'DJF' if target_date.month in [12, 1, 2] else 'MAM' if target_date.month in [3, 4, 5] else 'JJA' if target_date.month in [6, 7, 8] else 'SON'
# #     cache_key = (nc_path, season_code)

# #     if cache_key not in SEASONAL_BG_CACHE:
# #         print(f"    -> [Cache Miss] Pre-computing {season_code} ASHRAE background (Runs ONLY ONCE per state/season!)")
# #         with xr.open_dataset(nc_path) as ds:
# #             ds_season = ds.isel(time=(ds['time'].dt.season == season_code))
# #             day_t = ds_season['DayTime_Avg_Tair'].values.flatten()
# #             day_q = ds_season['DayTime_Avg_Qair'].values.flatten()
# #             day_p = ds_season['DayTime_Avg_PSurf'].values.flatten()
# #             night_t = ds_season['NightTime_Avg_Tair'].values.flatten()
# #             night_q = ds_season['NightTime_Avg_Qair'].values.flatten()
# #             night_p = ds_season['NightTime_Avg_PSurf'].values.flatten()
        
# #         day_rh = calc_rh(day_t, day_q, day_p)
# #         night_rh = calc_rh(night_t, night_q, night_p)
        
# #         d_valid = np.isfinite(day_t) & np.isfinite(day_rh)
# #         n_valid = np.isfinite(night_t) & np.isfinite(night_rh)
        
# #         bins, rng = [50, 50], [[-15, 50], [0, 100]]
# #         day_H, xedges, yedges = np.histogram2d(day_t[d_valid], day_rh[d_valid], bins=bins, range=rng)
# #         night_H, _, _ = np.histogram2d(night_t[n_valid], night_rh[n_valid], bins=bins, range=rng)
        
# #         SEASONAL_BG_CACHE[cache_key] = {'day_H': day_H, 'night_H': night_H, 'xedges': xedges, 'yedges': yedges}
        
# #     return SEASONAL_BG_CACHE[cache_key]

# # def calc_sat_vapor_pressure(t_celsius): return 611.2 * np.exp((17.67 * t_celsius) / (t_celsius + 243.5))
# # def calc_rh(t_air, q_air, p_surf):
# #     w = q_air / (1.0 - q_air)
# #     e = (w * p_surf) / (0.622 + w)
# #     return np.clip((e / calc_sat_vapor_pressure(t_air)) * 100.0, 0, 100)

# # def get_ashrae_bounds(t_min, t_max, rh_min, rh_max, dp_min, dp_max):
# #     t_grid = np.linspace(t_min, t_max, 200)
# #     vp_sat_grid = calc_sat_vapor_pressure(t_grid)
# #     return t_grid, np.maximum(rh_min, (calc_sat_vapor_pressure(dp_min)/vp_sat_grid)*100), np.minimum(rh_max, (calc_sat_vapor_pressure(dp_max)/vp_sat_grid)*100)

# # def get_max_enthalpy(t_max, dp_max):
# #     vp = calc_sat_vapor_pressure(dp_max)
# #     w = 0.622 * vp / (101325 - vp)
# #     return 1.006 * t_max + w * (2501 + 1.86 * t_max)

# # ASHRAE_CLASSES = [
# #     {'name': 'A4', 't': (5, 45), 'rh': (8, 90), 'dp': (-12, 24), 'color': 'lightgreen', 'alpha': 0.05},
# #     {'name': 'A3', 't': (5, 40), 'rh': (8, 85), 'dp': (-12, 24), 'color': 'limegreen', 'alpha': 0.05},
# #     {'name': 'A2', 't': (10, 35), 'rh': (8, 80), 'dp': (-12, 21), 'color': 'forestgreen', 'alpha': 0.05},
# #     {'name': 'A1', 't': (15, 32), 'rh': (8, 80), 'dp': (-12, 17), 'color': 'darkgreen', 'alpha': 0.05}
# # ]

# # # ==========================================
# # # 1. STATS COMPUTATION
# # # ==========================================
# # def compute_threshold_stats(daily_path, hourly_path, thresh_path, target_date_str, dc_lat, dc_lon, is_cold=False):
# #     target_date = pd.to_datetime(target_date_str)
# #     start_date = target_date - pd.Timedelta(days=14)
# #     end_date_full = target_date + pd.Timedelta(hours=23) 
    
# #     ds_hourly = xr.open_dataset(hourly_path)
# #     ds_thresh = xr.open_dataset(thresh_path)
    
# #     hourly_data = ds_hourly.sel(lat=dc_lat, lon=dc_lon, method='nearest').sel(time=slice(start_date, end_date_full)).load()
# #     history_data = hourly_data.sel(time=slice(start_date, target_date - pd.Timedelta(hours=1)))
# #     enth_history = history_data.enthalpy.values
    
# #     month_str = target_date.strftime('%Y-%m')

# #     # Assign threshold quantile dynamically: 98th for warm, 2nd for cold
# #     target_quantile = 0.02 if is_cold else 0.98
# #     monthly_thresh = ds_thresh.sel(lat=dc_lat, lon=dc_lon, quantile=target_quantile, method='nearest').sel(time=month_str).mean(dim='time')

# #     day_t = float(monthly_thresh.DayTime_Avg_enthalpy_thresholds.values)
# #     night_t = float(monthly_thresh.NightTime_Avg_enthalpy_thresholds.values)
    
# #     stats = {'day_val': day_t, 'night_val': night_t, 'day_hours': 0, 'day_cross': 0, 'night_hours': 0, 'night_cross': 0, 'day_max_sustained': 0, 'night_max_sustained': 0}
    
# #     # 1. Calculate 14-Day Event Crossings & Sustained Hours
# #     if len(enth_history) > 0:
# #         enth_diff = np.diff(enth_history)
        
# #         # If cold event, track the max drop (most negative value). If warm, max jump.
# #         if is_cold:
# #             stats['max_hourly_jump'] = float(np.min(enth_diff)) if len(enth_diff) > 0 else 0.0
# #         else:
# #             stats['max_hourly_jump'] = float(np.max(enth_diff)) if len(enth_diff) > 0 else 0.0
            
# #         for thresh, prefix in [(day_t, 'day'), (night_t, 'night')]:
# #             # Cross logic: 'above' threshold for warm, 'below' threshold for cold
# #             if is_cold:
# #                 event_active = (enth_history < thresh).astype(int)
# #             else:
# #                 event_active = (enth_history > thresh).astype(int)
                
# #             stats[f'{prefix}_hours'] = int(np.sum(event_active))
            
# #             crossings = np.sum(np.diff(event_active) == 1)
# #             if event_active[0] == 1: crossings += 1 
# #             stats[f'{prefix}_cross'] = int(crossings)
            
# #             padded = np.pad(event_active, (1, 1), mode='constant')
# #             starts = np.where(np.diff(padded) == 1)[0]
# #             ends = np.where(np.diff(padded) == -1)[0]
# #             lengths = ends - starts
# #             stats[f'{prefix}_max_sustained'] = int(np.max(lengths)) if len(lengths) > 0 else 0

# #     # 2. Hourly Surges (Max - Min Enthalpy)
# #     day_before_start = target_date - pd.Timedelta(days=1)
# #     day_before_end = target_date - pd.Timedelta(hours=1)
# #     enth_day_before = hourly_data.sel(time=slice(day_before_start, day_before_end)).enthalpy.values
    
# #     if len(enth_day_before) > 0:
# #         stats['surge_day_before'] = float(np.max(enth_day_before) - np.min(enth_day_before))
# #     else:
# #         stats['surge_day_before'] = 0.0
        
# #     day_of_end = target_date + pd.Timedelta(hours=23)
# #     enth_day_of = hourly_data.sel(time=slice(target_date, day_of_end)).enthalpy.values
    
# #     if len(enth_day_of) > 0:
# #         stats['surge_day_of'] = float(np.max(enth_day_of) - np.min(enth_day_of))
# #     else:
# #         stats['surge_day_of'] = 0.0
            
# #     ds_hourly.close(); ds_thresh.close()
# #     return stats

# # # ==========================================
# # # 2. PLOTTING FUNCTIONS (INDIVIDUAL & SUMMARY)
# # # ==========================================
# # def plot_datacenter_heat_map_tx(ax, target_date, df, ds_path, dc_id=None, is_summary=False, dc_list=None):
# #     target_dc = df[df['id'] == dc_id] if not is_summary else df[df['id'] == dc_list[0]]
# #     if target_dc.empty: return
        
# #     state_abb = target_dc['state_abb'].values[0]
# #     state_dcs = df[df['state_abb'] == state_abb]
# #     aws_operators = ['Amazon Web Services', 'AWS', 'Amazon']
# #     aws_dcs = state_dcs[state_dcs['operator'].isin(aws_operators)]
# #     non_aws_dcs = state_dcs[~state_dcs['operator'].isin(aws_operators)]

# #     ds = xr.open_dataset(ds_path)
# #     try: day_temp = ds.sel(time=target_date)['DayTime_Avg_Tair']
# #     except KeyError: ds.close(); return

# #     title = f"Heat Analysis ({target_date})" if not is_summary else f"Regional Heat Map - ALL DCs ({target_date})"
# #     ax.set_title(title, fontsize=12, fontweight='bold')

# #     temp_plot = ax.pcolormesh(ds.lon, ds.lat, day_temp, cmap='YlOrRd', shading='auto', alpha=0.85)
# #     cbar = plt.colorbar(temp_plot, ax=ax, fraction=0.046, pad=0.04)
# #     cbar.set_label('Avg Daytime Temp (°C)', fontsize=10)

# #     ax.scatter(non_aws_dcs['lon'], non_aws_dcs['lat'], c='grey', s=20, alpha=0.7, edgecolor='whitesmoke', linewidth=0.5, zorder=3)
# #     ax.scatter(aws_dcs['lon'], aws_dcs['lat'], c='black', s=40, marker='^', edgecolor='white', linewidth=0.8, zorder=4)

# #     if not is_summary and dc_id:
# #         t_lat, t_lon = target_dc['lat'].values[0], target_dc['lon'].values[0]
# #         ax.add_patch(patches.Rectangle((t_lon - 0.04, t_lat - 0.04), 0.08, 0.08, linewidth=2.5, edgecolor='purple', facecolor='none', zorder=6))

# #     def format_lon(x, pos): return f"{abs(x):g}°W" if x < 0 else f"{x:g}°E"
# #     def format_lat(x, pos): return f"{x:g}°N" if x > 0 else f"{abs(x):g}°S"
# #     ax.xaxis.set_major_formatter(FuncFormatter(format_lon))
# #     ax.yaxis.set_major_formatter(FuncFormatter(format_lat))
# #     ax.tick_params(axis='both', labelsize=8)
# #     ax.set_xlim(ds.lon.min().values, ds.lon.max().values)
# #     ax.set_ylim(ds.lat.min().values, ds.lat.max().values)
# #     ax.grid(True, linestyle=':', color='black', alpha=0.3, zorder=1)
# #     ds.close()

# # def plot_failure_event_with_baselines(axes, ds_path, thresh_path, target_date_str, df, dc_id=None, is_summary=False, dc_list=None, is_cold=False):
# #     ax1, ax2, ax3 = axes
# #     target_date = pd.to_datetime(target_date_str)
# #     start_date = target_date - pd.Timedelta(days=14)
# #     end_date = target_date + pd.Timedelta(days=3)
# #     month_str = target_date.strftime('%Y-%m')

# #     ds = xr.open_dataset(ds_path)
# #     ds_thresh = xr.open_dataset(thresh_path)
    
# #     target_quantile = 0.02 if is_cold else 0.98

# #     if is_summary:
# #         dc_infos = df[df['id'].isin(dc_list)]
# #         lats, lons = xr.DataArray(dc_infos['lat'].values, dims='points'), xr.DataArray(dc_infos['lon'].values, dims='points')
# #         event_data = ds.sel(lat=lats, lon=lons, method='nearest').sel(time=slice(start_date, end_date))
# #         m_data = event_data.mean(dim='points')
# #         s_data = event_data.std(dim='points')
# #         times = m_data.time.values
# #     else:
# #         dc_lat, dc_lon = df[df['id'] == dc_id]['lat'].values[0], df[df['id'] == dc_id]['lon'].values[0]
# #         event_data = ds.sel(lat=dc_lat, lon=dc_lon, method='nearest').sel(time=slice(start_date, end_date))
# #         m_data = event_data 
# #         times = event_data.time.values
# #         monthly_thresh = ds_thresh.sel(lat=dc_lat, lon=dc_lon, quantile=target_quantile, method='nearest').sel(time=month_str).mean(dim='time')

# #     day_times = times + pd.Timedelta(hours=12)

# #     # 1. Temp
# #     ax1.plot(day_times, m_data.DayTime_Avg_Tair, label='Day Avg', color='darkorange', linewidth=2)
# #     ax1.plot(times, m_data.NightTime_Avg_Tair, label='Night Avg', color='purple', linewidth=2)
    
# #     if is_summary:
# #         ax1.fill_between(day_times, m_data.DayTime_Avg_Tair - s_data.DayTime_Avg_Tair, m_data.DayTime_Avg_Tair + s_data.DayTime_Avg_Tair, color='darkorange', alpha=0.5)
# #         ax1.fill_between(times, m_data.NightTime_Avg_Tair - s_data.NightTime_Avg_Tair, m_data.NightTime_Avg_Tair + s_data.NightTime_Avg_Tair, color='purple', alpha=0.5)
# #     else:
# #         ax1.plot(day_times, event_data.DayTime_Tair_max, label='Day Max', color='firebrick', linestyle='--', alpha=0.5)
# #         ax1.plot(times, event_data.NightTime_Tair_max, label='Night Max', color='indigo', linestyle='--', alpha=0.5)
    
# #     ax1.set_ylabel('Temp (°C)', fontsize=9)
# #     ax1.set_title('Daily Build-up (14 Days Prior)' if not is_summary else 'Statewide Daily Build-up (Mean ± 1 SD)', fontsize=12, fontweight='bold')
# #     ax1.legend(loc='upper left', ncol=2 if not is_summary else 1, fontsize=7)
    
# #     ax_min, ax_max = (-15, 25) if is_cold else (10, 50)
# #     ax1.set_ylim(ax_min, ax_max); ax1.grid(True, alpha=0.3)

# #     # 2. Enthalpy
# #     ax2.plot(day_times, m_data.DayTime_Avg_enthalpy, color='darkorange', linewidth=2, label='Day Enthalpy')
# #     ax2.plot(times, m_data.NightTime_Avg_enthalpy, color='purple', linewidth=2, label='Night Enthalpy')
    
# #     if is_summary:
# #         ax2.fill_between(day_times, m_data.DayTime_Avg_enthalpy - s_data.DayTime_Avg_enthalpy, m_data.DayTime_Avg_enthalpy + s_data.DayTime_Avg_enthalpy, color='darkorange', alpha=0.5)
# #         ax2.fill_between(times, m_data.NightTime_Avg_enthalpy - s_data.NightTime_Avg_enthalpy, m_data.NightTime_Avg_enthalpy + s_data.NightTime_Avg_enthalpy, color='purple', alpha=0.5)
        
# #         monthly_t_all = ds_thresh.sel(lat=lats, lon=lons, method='nearest').sel(time=month_str).mean(dim='time')
        
# #         try:
# #             q_d = monthly_t_all.sel(quantile=target_quantile)
# #             d_m, d_s = q_d.DayTime_Avg_enthalpy_thresholds.mean(dim='points').values, q_d.DayTime_Avg_enthalpy_thresholds.std(dim='points').values
# #             n_m, n_s = q_d.NightTime_Avg_enthalpy_thresholds.mean(dim='points').values, q_d.NightTime_Avg_enthalpy_thresholds.std(dim='points').values
            
# #             ax2.axhline(d_m, color='red' if not is_cold else 'deepskyblue', linestyle='-.', alpha=0.7, label=f'{int(target_quantile*100)}th Pct (Day)')
# #             ax2.axhspan(d_m - d_s, d_m + d_s, color='red' if not is_cold else 'deepskyblue', alpha=0.15)
# #             ax2.axhline(n_m, color='indigo' if not is_cold else 'blue', linestyle='-.', alpha=0.7, label=f'{int(target_quantile*100)}th Pct (Night)')
# #             ax2.axhspan(n_m - n_s, n_m + n_s, color='indigo' if not is_cold else 'blue', alpha=0.15)
# #         except: pass
            
# #     else:
# #         ax2.axhline(monthly_thresh.DayTime_Avg_enthalpy_thresholds.values, color='firebrick' if not is_cold else 'deepskyblue', linestyle='-.', linewidth=1.5, label=f'{int(target_quantile*100)}th Pct (Day)')
# #         ax2.axhline(monthly_thresh.NightTime_Avg_enthalpy_thresholds.values, color='indigo' if not is_cold else 'blue', linestyle='-.', linewidth=1.5, label=f'{int(target_quantile*100)}th Pct (Night)')
        
# #     for ac in ASHRAE_CLASSES:
# #         h_max = get_max_enthalpy(ac['t'][1], ac['dp'][1])
# #         ax2.axhline(h_max, color=ac['color'], linestyle=':', linewidth=1.5, label=f"ASHRAE {ac['name']} Max")
        
# #     ax2.set_ylabel('Enthalpy (kJ/kg)', fontsize=9)
# #     ax2.legend(loc='upper left', ncol=4, fontsize=6)
    
# #     ax_min_e, ax_max_e = (-10, 50) if is_cold else (20, 95)
# #     ax2.set_ylim(ax_min_e, ax_max_e)
# #     ax2.grid(True, alpha=0.3)

# #     # 3. Humidity
# #     ax3.plot(day_times, m_data.DayTime_Avg_Qair, color='darkorange', linewidth=2)
# #     ax3.plot(times, m_data.NightTime_Avg_Qair, color='purple', linewidth=2)
    
# #     if is_summary:
# #         ax3.fill_between(day_times, m_data.DayTime_Avg_Qair - s_data.DayTime_Avg_Qair, m_data.DayTime_Avg_Qair + s_data.DayTime_Avg_Qair, color='darkorange', alpha=0.5)
# #         ax3.fill_between(times, m_data.NightTime_Avg_Qair - s_data.NightTime_Avg_Qair, m_data.NightTime_Avg_Qair + s_data.NightTime_Avg_Qair, color='purple', alpha=0.5)
        
# #     ax3.set_ylabel('Qair (kg/kg)', fontsize=9)
# #     ax3.set_ylim(0.0, 0.02); ax3.grid(True, alpha=0.3)

# #     for ax in axes: 
# #         ax.axvspan(target_date, target_date + pd.Timedelta(days=1), color='red' if not is_cold else 'cyan', alpha=0.15)
        
# #     ax3.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
# #     ds.close(); ds_thresh.close()

# # def plot_hourly_failure_event(axes, hourly_path, thresh_path, target_date_str, df, dc_id=None, is_summary=False, dc_list=None, is_cold=False):
# #     ax1, ax2, ax3 = axes
# #     target_date = pd.to_datetime(target_date_str)
# #     start_date = target_date - pd.Timedelta(days=14)
# #     end_date = target_date + pd.Timedelta(days=3)
# #     month_str = target_date.strftime('%Y-%m')
    
# #     target_quantile = 0.02 if is_cold else 0.98

# #     ds_hourly, ds_thresh = xr.open_dataset(hourly_path), xr.open_dataset(thresh_path)

# #     if is_summary:
# #         dc_infos = df[df['id'].isin(dc_list)]
# #         lats, lons = xr.DataArray(dc_infos['lat'].values, dims='points'), xr.DataArray(dc_infos['lon'].values, dims='points')
# #         event_data = ds_hourly.sel(lat=lats, lon=lons, method='nearest').sel(time=slice(start_date, end_date)).load()
# #         m_data, s_data = event_data.mean(dim='points'), event_data.std(dim='points')
# #         times = m_data.time.values
# #     else:
# #         dc_lat, dc_lon = df[df['id'] == dc_id]['lat'].values[0], df[df['id'] == dc_id]['lon'].values[0]
# #         event_data = ds_hourly.sel(lat=dc_lat, lon=dc_lon, method='nearest').sel(time=slice(start_date, end_date)).load()
# #         m_data = event_data
# #         times = event_data.time.values
# #         monthly_thresh = ds_thresh.sel(lat=dc_lat, lon=dc_lon, quantile=target_quantile, method='nearest').sel(time=month_str).mean(dim='time')

# #     lc = 'teal' if not is_cold else 'royalblue'
    
# #     # 1. Hourly Temp
# #     ax1.plot(times, m_data.Tair_C, color=lc, linewidth=1.5)
# #     if is_summary: ax1.fill_between(times, m_data.Tair_C - s_data.Tair_C, m_data.Tair_C + s_data.Tair_C, color=lc, alpha=0.5)
# #     ax1.set_ylabel('Temp (°C)', fontsize=9)
# #     ax1.set_title('Hourly Fluctuations (14 Days Prior)' if not is_summary else 'Statewide Hourly Build-up (Mean ± 1 SD)', fontsize=12, fontweight='bold')
    
# #     ax_min, ax_max = (-15, 25) if is_cold else (10, 50)
# #     ax1.set_ylim(ax_min, ax_max); ax1.grid(True, alpha=0.3)

# #     # 2. Hourly Enthalpy
# #     ax2.plot(times, m_data.enthalpy, color=lc, linewidth=1.5)
# #     if is_summary:
# #         ax2.fill_between(times, m_data.enthalpy - s_data.enthalpy, m_data.enthalpy + s_data.enthalpy, color=lc, alpha=0.5)
# #         monthly_t_all = ds_thresh.sel(lat=lats, lon=lons, method='nearest').sel(time=month_str).mean(dim='time')
# #         try:
# #             q_d = monthly_t_all.sel(quantile=target_quantile)
# #             d_m, d_s = q_d.DayTime_Avg_enthalpy_thresholds.mean(dim='points').values, q_d.DayTime_Avg_enthalpy_thresholds.std(dim='points').values
# #             n_m, n_s = q_d.NightTime_Avg_enthalpy_thresholds.mean(dim='points').values, q_d.NightTime_Avg_enthalpy_thresholds.std(dim='points').values
            
# #             ax2.axhspan(d_m - d_s, d_m + d_s, color='red' if not is_cold else 'deepskyblue', alpha=0.15)
# #             ax2.axhline(d_m, color='red' if not is_cold else 'deepskyblue', linestyle='-.', alpha=0.7)
# #             ax2.axhspan(n_m - n_s, n_m + n_s, color='indigo' if not is_cold else 'blue', alpha=0.15)
# #             ax2.axhline(n_m, color='indigo' if not is_cold else 'blue', linestyle='-.', alpha=0.7)
# #         except: pass
        
# #         for ac in ASHRAE_CLASSES:
# #             h_max = get_max_enthalpy(ac['t'][1], ac['dp'][1])
# #             ax2.axhline(h_max, color=ac['color'], linestyle=':', linewidth=1.5)
# #     else:
# #         ax2.axhline(monthly_thresh.DayTime_Avg_enthalpy_thresholds.values, color='firebrick' if not is_cold else 'deepskyblue', linestyle='-.', linewidth=1.5)
# #         ax2.axhline(monthly_thresh.NightTime_Avg_enthalpy_thresholds.values, color='midnightblue' if not is_cold else 'blue', linestyle='-.', linewidth=1.5)
        
# #     ax2.set_ylabel('Enthalpy', fontsize=9)
# #     ax_min_e, ax_max_e = (-10, 50) if is_cold else (20, 95)
# #     ax2.set_ylim(ax_min_e, ax_max_e); ax2.grid(True, alpha=0.3)

# #     # 3. Hourly Humidity
# #     ax3.plot(times, m_data.Qair, color=lc, linewidth=1.5)
# #     if is_summary: ax3.fill_between(times, m_data.Qair - s_data.Qair, m_data.Qair + s_data.Qair, color=lc, alpha=0.5)
# #     ax3.set_ylabel('Qair', fontsize=9); ax3.set_ylim(0.0, 0.02); ax3.grid(True, alpha=0.3)

# #     for ax in axes: ax.axvspan(target_date, target_date + pd.Timedelta(days=1), color='red' if not is_cold else 'cyan', alpha=0.15)
# #     ax3.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
# #     ds_hourly.close(); ds_thresh.close()
            

# # def plot_rh_seasonal_envelope(axes, nc_path, target_date_str, df, dc_id=None, is_summary=False, dc_list=None):
# #     ax1, ax2 = axes
# #     bg_data = get_precomputed_ashrae_background(nc_path, target_date_str)
    
# #     with xr.open_dataset(nc_path) as ds:
# #         if is_summary:
# #             dc_infos = df[df['id'].isin(dc_list)]
# #             lats, lons = xr.DataArray(dc_infos['lat'].values, dims='points'), xr.DataArray(dc_infos['lon'].values, dims='points')
# #             tgt_ds = ds.sel(lat=lats, lon=lons, method='nearest').sel(time=target_date_str)
            
# #             tgt_day_t = tgt_ds['DayTime_Avg_Tair'].values
# #             tgt_day_rh = calc_rh(tgt_day_t, tgt_ds['DayTime_Avg_Qair'].values, tgt_ds['DayTime_Avg_PSurf'].values)
# #             dt_m, dt_s, dr_m, dr_s = np.nanmean(tgt_day_t), np.nanstd(tgt_day_t), np.nanmean(tgt_day_rh), np.nanstd(tgt_day_rh)

# #             tgt_nt_t = tgt_ds['NightTime_Avg_Tair'].values
# #             tgt_nt_rh = calc_rh(tgt_nt_t, tgt_ds['NightTime_Avg_Qair'].values, tgt_ds['NightTime_Avg_PSurf'].values)
# #             nt_m, nt_s, nr_m, nr_s = np.nanmean(tgt_nt_t), np.nanstd(tgt_nt_t), np.nanmean(tgt_nt_rh), np.nanstd(tgt_nt_rh)
# #             found_target = True
# #         else:
# #             dc_info = df[df['id'] == dc_id]
# #             if dc_info.empty: return
# #             try:
# #                 tgt_ds = ds.sel(lat=dc_info['lat'].values[0], lon=dc_info['lon'].values[0], method='nearest').sel(time=target_date_str)
# #                 found_target, tgt_day_t = True, tgt_ds['DayTime_Avg_Tair'].item()
# #                 tgt_day_rh = calc_rh(tgt_day_t, tgt_ds['DayTime_Avg_Qair'].item(), tgt_ds['DayTime_Avg_PSurf'].item())
# #                 tgt_night_t = tgt_ds['NightTime_Avg_Tair'].item()
# #                 tgt_night_rh = calc_rh(tgt_night_t, tgt_ds['NightTime_Avg_Qair'].item(), tgt_ds['NightTime_Avg_PSurf'].item())
# #             except: found_target = False

# #     def format_panel(ax, H, xedges, yedges, title):
# #         H_masked = np.ma.masked_where(H < 1, H)
# #         ax.pcolormesh(xedges, yedges, H_masked.T, cmap='inferno', alpha=0.9, zorder=1, rasterized=True)
# #         for ac in ASHRAE_CLASSES:
# #             t_grid, b_bnd, t_bnd = get_ashrae_bounds(*ac['t'], *ac['rh'], *ac['dp'])
# #             ax.fill_between(t_grid, b_bnd, t_bnd, color=ac['color'], alpha=ac['alpha'], zorder=2)
# #             ax.plot(t_grid, t_bnd, color=ac['color'], linewidth=1, zorder=3)
# #             ax.plot(t_grid, b_bnd, color=ac['color'], linewidth=1, zorder=3)
# #             ax.plot([t_grid[0], t_grid[0]], [b_bnd[0], t_bnd[0]], color=ac['color'], linewidth=1.5, zorder=3)
# #             ax.plot([t_grid[-1], t_grid[-1]], [b_bnd[-1], t_bnd[-1]], color=ac['color'], linewidth=1.5, zorder=3)
# #         ax.set_title(title, fontsize=12, fontweight='bold')
# #         ax.set_xlim(-15, 50); ax.set_ylim(0, 100); ax.grid(alpha=0.3, linestyle='--')
# #         for i, t in enumerate([25, 30, 35, 40]): ax.text(t, 15, f'A{i+1}', color='darkgreen', fontsize=5, fontweight='bold')

# #     format_panel(ax1, bg_data['day_H'], bg_data['xedges'], bg_data['yedges'], "ASHRAE (Daytime)")
# #     ax1.set_xlabel('Temp (°C)', fontsize=9); ax1.set_ylabel('Relative Humidity (%)', fontsize=9)
# #     if found_target: 
# #         if is_summary: ax1.errorbar(dt_m, dr_m, xerr=dt_s, yerr=dr_s, fmt='*', color='#9f00ff', markersize=15, capsize=3, zorder=5)
# #         else: ax1.scatter(tgt_day_t, tgt_day_rh, color='#9f00ff', s=150, marker='*', zorder=5)

# #     format_panel(ax2, bg_data['night_H'], bg_data['xedges'], bg_data['yedges'], "ASHRAE (Nighttime)")
# #     ax2.set_xlabel('Temp (°C)', fontsize=9)
# #     if found_target: 
# #         if is_summary: ax2.errorbar(nt_m, nr_m, xerr=nt_s, yerr=nr_s, fmt='*', color='#9f00ff', markersize=15, capsize=3, zorder=5)
# #         else: ax2.scatter(tgt_night_t, tgt_night_rh, color='#9f00ff', s=150, marker='*', zorder=5)


# # # ==========================================
# # # 3. PDF GENERATION LOGIC 
# # # ==========================================
# # def draw_table(ax_table, stats_input, title, is_summary=False, is_cold=False):
# #     if is_summary:
# #         def get_ms(key, prefix=""):
# #             vals = [s[key] for s in stats_input if np.isfinite(s[key])]
# #             return f"{prefix}{np.nanmean(vals):.1f} ± {np.nanstd(vals):.1f}" if vals else "N/A"
        
# #         def get_der_ms(num_key, den_key):
# #             vals = [s[num_key]/s[den_key] for s in stats_input if s[den_key] > 0]
# #             return f"{np.nanmean(vals):.1f} ± {np.nanstd(vals):.1f}" if vals else "0.0 ± 0.0"

# #         d_val = get_ms('day_val')
# #         n_val = get_ms('night_val')
# #         d_cross = get_ms('day_cross')
# #         d_hours = get_ms('day_hours')
# #         d_avg = get_der_ms('day_hours', 'day_cross')
# #         d_sust = get_ms('day_max_sustained')
        
# #         n_cross = get_ms('night_cross')
# #         n_hours = get_ms('night_hours')
# #         n_avg = get_der_ms('night_hours', 'night_cross')
# #         n_sust = get_ms('night_max_sustained')
        
# #         s_before = get_ms('surge_day_before')
# #         s_of = get_ms('surge_day_of')
        
# #     else:
# #         stats = stats_input
# #         d_val = f"{stats['day_val']:.1f}" if np.isfinite(stats['day_val']) else "N/A"
# #         n_val = f"{stats['night_val']:.1f}" if np.isfinite(stats['night_val']) else "N/A"
        
# #         d_cross = f"{stats['day_cross']:.0f}"
# #         d_hours = f"{stats['day_hours']:.0f}"
# #         d_avg = f"{stats['day_hours'] / stats['day_cross']:.1f}" if stats['day_cross'] > 0 else "0.0"
# #         d_sust = f"{stats['day_max_sustained']:.1f}"
        
# #         n_cross = f"{stats['night_cross']:.0f}"
# #         n_hours = f"{stats['night_hours']:.0f}"
# #         n_avg = f"{stats['night_hours'] / stats['night_cross']:.1f}" if stats['night_cross'] > 0 else "0.0"
# #         n_sust = f"{stats['night_max_sustained']:.1f}"
        
# #         s_before = f"{stats['surge_day_before']:.1f}"
# #         s_of = f"{stats['surge_day_of']:.1f}"

# #     table_data = [
# #         ['Daytime', d_val, d_cross, d_hours, d_avg, d_sust, s_before, s_of],
# #         ['Nighttime', n_val, n_cross, n_hours, n_avg, n_sust, s_before, s_of]
# #     ]
    
# #     # Text changes dynamically for cold events 
# #     status_text = "Below" if is_cold else "Exceeded"
# #     col_labels = [
# #         'Period', 'Threshold \n (kJ/kg)', 'Events \n (Crossings)', f'Total Hours \n {status_text}', 
# #         'Avg Hours / \n Event', 'Max Sustained \n Hours (Peak)', 'Day Before \n Range \n (Max-Min)', 'Day Of \n Range \n  (Max-Min)'
# #     ]

# #     ax_table.set_title(title, fontsize=10, fontweight='bold', pad=5)
# #     table = ax_table.table(cellText=table_data, colLabels=col_labels, loc='center', cellLoc='center', bbox=[0, 0, 1, 1])
# #     table.auto_set_font_size(False); table.set_fontsize(6)
    
# #     for (i, j), cell in table.get_celld().items():
# #         if i == 0: 
# #             cell.set_text_props(weight='bold', color='white')
# #             cell.set_facecolor('#4c4c4c')
# #             cell.set_height(0.45) 
# #         else: 
# #             cell.set_facecolor('#f2f2f2' if i % 2 == 0 else 'white')
# #             cell.set_height(0.275) 


# # def get_file_paths(state_abb):
# #     if state_abb == 'VA':
# #         return ('/discover/nobackup/cmbreen/datacenters/virginia_hourly/va_Daily_DayNight_Summary_CORRECTED.nc',
# #                 '/discover/nobackup/cmbreen/datacenters/virginia_pure_hourly/va_Pure_Hourly_Summary_FIXED.nc',
# #                 '/discover/nobackup/cmbreen/datacenters/virginia_hourly/va_daynight_threshold.nc')
# #     return ('/discover/nobackup/cmbreen/datacenters/texas_hourly/tx_Daily_DayNight_Summary_CORRECTED.nc',
# #             '/discover/nobackup/cmbreen/datacenters/texas_pure_hourly/tx_Pure_Hourly_Summary_FIXED.nc',
# #             '/discover/nobackup/cmbreen/datacenters/texas_hourly/tx_daynight_threshold.nc')

# # def generate_master_panel(pdf, target_date, df, state_abb, dc_id=None, is_summary=False, dc_list=None, all_stats=None, is_cold=False):
# #     daily_nc, hourly_nc, thresh_nc = get_file_paths(state_abb)
# #     fig = plt.figure(figsize=(16, 9), dpi=150)
# #     gs = GridSpec(2, 2, figure=fig, width_ratios=[1, 1.2], height_ratios=[1, 1], wspace=0.15, hspace=0.25)
    
# #     if is_summary:
# #         fig.suptitle(f"STATEWIDE SUMMARY DASHBOARD | State: {state_abb} | Target Date: {target_date}", fontsize=18, fontweight='bold', y=0.96)
# #     else:
# #         operator = df[df['id'] == dc_id]['operator'].values[0]
# #         # In case operator is NaN, try name
# #         if pd.isna(operator): operator = df[df['id'] == dc_id]['name'].values[0]
# #         fig.suptitle(f"Datacenter Operations Dashboard | ID: {dc_id} ({operator}) | Target Date: {target_date}", fontsize=18, fontweight='bold', y=0.96)

# #     # 1. Top Left (Map & Table)
# #     gs_left = gs[0, 0].subgridspec(2, 2, height_ratios=[2.5, 1], width_ratios=[0.85, 0.15], hspace=0.4)
# #     ax_map = fig.add_subplot(gs_left[0, 0]); ax_table = fig.add_subplot(gs_left[1, :]); ax_table.axis('off')
    
# #     plot_datacenter_heat_map_tx(ax_map, target_date, df, daily_nc, dc_id=dc_id, is_summary=is_summary, dc_list=dc_list)

# #     if is_summary:
# #         surge_vals = [s['max_hourly_jump'] for s in all_stats if 'max_hourly_jump' in s]
# #         max_surge_m = np.nanmean(surge_vals) if surge_vals else 0.0
# #         max_surge_s = np.nanstd(surge_vals) if surge_vals else 0.0
        
# #         # Uses explicit + formatting so positive jumps get a '+' and drops get a '-' automatically
# #         title_str = f"Statewide Average - 14-Day Pre-Event Summary (Avg Max Hourly Change: {max_surge_m:+.1f} ± {max_surge_s:.1f} kJ/kg)"
# #         draw_table(ax_table, all_stats, title_str, is_summary=True, is_cold=is_cold)
# #     else:
# #         dc_lat, dc_lon = df[df['id'] == dc_id]['lat'].values[0], df[df['id'] == dc_id]['lon'].values[0]
# #         stats = compute_threshold_stats(daily_nc, hourly_nc, thresh_nc, target_date, dc_lat, dc_lon, is_cold=is_cold)
# #         max_surge = stats.get('max_hourly_jump', 0.0)
        
# #         draw_table(ax_table, stats, f"14-Day Pre-Event Summary (Max Hourly Change: {max_surge:+.1f} kJ/kg)", is_summary=False, is_cold=is_cold)

# #     # 2. Top Right (Daily)
# #     gs_daily = gs[0, 1].subgridspec(3, 1, hspace=0.1)
# #     ax_d1, ax_d2, ax_d3 = fig.add_subplot(gs_daily[0, 0]), fig.add_subplot(gs_daily[1, 0]), fig.add_subplot(gs_daily[2, 0])
# #     plt.setp(ax_d1.get_xticklabels(), visible=False); plt.setp(ax_d2.get_xticklabels(), visible=False)
# #     plot_failure_event_with_baselines([ax_d1, ax_d2, ax_d3], daily_nc, thresh_nc, target_date, df, dc_id, is_summary, dc_list, is_cold=is_cold)

# #     # 3. Bottom Left (ASHRAE)
# #     gs_ashrae = gs[1, 0].subgridspec(1, 2, wspace=0.1)
# #     ax_a1, ax_a2 = fig.add_subplot(gs_ashrae[0, 0]), fig.add_subplot(gs_ashrae[0, 1])
# #     plt.setp(ax_a2.get_yticklabels(), visible=False)
# #     plot_rh_seasonal_envelope([ax_a1, ax_a2], daily_nc, target_date, df, dc_id, is_summary, dc_list)

# #     # 4. Bottom Right (Hourly)
# #     gs_hourly = gs[1, 1].subgridspec(3, 1, hspace=0.1)
# #     ax_h1, ax_h2, ax_h3 = fig.add_subplot(gs_hourly[0, 0]), fig.add_subplot(gs_hourly[1, 0]), fig.add_subplot(gs_hourly[2, 0])
# #     plt.setp(ax_h1.get_xticklabels(), visible=False); plt.setp(ax_h2.get_xticklabels(), visible=False)
# #     plot_hourly_failure_event([ax_h1, ax_h2, ax_h3], hourly_nc, thresh_nc, target_date, df, dc_id, is_summary, dc_list, is_cold=is_cold)

# #     pdf.savefig(fig, bbox_inches='tight')
# #     plt.close(fig)
# #     return stats if not is_summary else None

# # # ==========================================
# # # 4. MAIN EXECUTION 
# # # ==========================================
# # if __name__ == "__main__":
# #     df = pd.read_csv('~/INNOVATE/im3_open_source_data_center_atlas_v2026.02.09.csv')
    
# #     tx_daily_nc = '/discover/nobackup/cmbreen/datacenters/texas_hourly/tx_Daily_DayNight_Summary_CORRECTED.nc'
# #     with xr.open_dataset(tx_daily_nc) as ds_tx:
# #         tx_min_lat, tx_max_lat = ds_tx.lat.min().item(), ds_tx.lat.max().item()
# #         tx_min_lon, tx_max_lon = ds_tx.lon.min().item(), ds_tx.lon.max().item()
    
# #     tx_df = df[(df['state_abb'] == 'TX') & (df['lat'] >= tx_min_lat) & (df['lat'] <= tx_max_lat) & (df['lon'] >= tx_min_lon) & (df['lon'] <= tx_max_lon)]
    
# #     # -------------------------------------------------------------
# #     # CREATE SPECIFIC DATACENTER LISTS
# #     # -------------------------------------------------------------
# #     # 1. Warm Event Default Lists (All TX, AWS VA)
# #     tx_ids = tx_df['id'].tolist()
# #     aws_ops = ['Amazon Web Services', 'AWS', 'Amazon']
# #     va_ids = df[(df['state_abb'] == 'VA') & (df['operator'].isin(aws_ops))]['id'].tolist()

# #     # 2. Cold Event Meta Lists (Meta TX, Meta VA)
# #     # Checking both 'operator' and 'name' columns for "Meta" or "Facebook" (case-insensitive)
# #     tx_meta_mask = tx_df['operator'].str.contains('meta|facebook', case=False, na=False) | \
# #                    tx_df['name'].str.contains('meta|facebook', case=False, na=False)
# #     tx_meta_ids = tx_df[tx_meta_mask]['id'].tolist()
    
# #     va_meta_mask = (df['state_abb'] == 'VA') & \
# #                    (df['operator'].str.contains('meta|facebook', case=False, na=False) | \
# #                     df['name'].str.contains('meta|facebook', case=False, na=False))
# #     va_meta_ids = df[va_meta_mask]['id'].tolist()

# #     target_events = [
# #         {"date": "2012-06-29", "state": "VA", "desc": "AWS_us-east-1"},
# #         {"date": "2023-07-31", "state": "TX", "desc": "First_Major_Peak"},
# #         {"date": "2023-08-10", "state": "TX", "desc": "Summer_2023_Peak"},
# #         {"date": "2023-08-17", "state": "TX", "desc": "Late_Aug_Heatwave_1"},
# #         {"date": "2023-08-24", "state": "TX", "desc": "Late_Aug_Heatwave_2"},
# #         {"date": "2023-09-05", "state": "TX", "desc": "Sept_Heatwave"}, 
# #         {"date": "2025-02-11", "state": "TX", "desc": "Feb_Cold_Snap"}, 
# #         {"date": "2025-02-11", "state": "VA", "desc": "Feb_Cold_Snap"} 
# #     ]

# #     for event in target_events:
# #         event_date, event_state, event_desc = event["date"], event["state"], event["desc"]
        
# #         # Determine if this is a cold event based on the description
# #         is_cold_event = 'Cold' in event_desc
        
# #         # Determine which list of DCs to iterate over
# #         if is_cold_event:
# #             dc_list = va_meta_ids if event_state == 'VA' else tx_meta_ids
# #         else:
# #             dc_list = va_ids if event_state == 'VA' else tx_ids

# #         # Safeguard just in case no datacenters are found
# #         if not dc_list:
# #             print(f"\nWARNING: No datacenters found for {event_state} on {event_date}. Skipping.")
# #             continue

# #         output_dir = "/discover/nobackup/cmbreen/datacenters/output_pdfs/" 
# #         os.makedirs(output_dir, exist_ok=True) 

# #         output_pdf = f"{output_dir}Datacenter_Panels_{event_state}_{event_date}_{event_desc}.pdf"
# #         print(f"\n{'='*50}\nCreating {output_pdf} ({len(dc_list)} individual pages + 1 Summary)\n{'='*50}")
        
# #         event_stats_list = []
# #         with PdfPages(output_pdf) as pdf:
# #             # 1. Generate Individual Panels
# #             for i, dc_id in enumerate(dc_list):
# #                 print(f"  [{i+1}/{len(dc_list)}] Processing DC {dc_id} on {event_date}...")
# #                 try:
# #                     stats = generate_master_panel(pdf, event_date, df, event_state, dc_id=dc_id, is_summary=False, is_cold=is_cold_event)
# #                     if stats: event_stats_list.append(stats)
# #                 except Exception as e:
# #                     print(f"  -> ERROR plotting DC {dc_id}: {e}")
                    
# #             # 2. Generate Final Statewide Summary Panel
# #             if event_stats_list:
# #                 print(f"  [+] Generating Statewide Summary Panel...")
# #                 generate_master_panel(pdf, event_date, df, event_state, is_summary=True, dc_list=dc_list, all_stats=event_stats_list, is_cold=is_cold_event)

# #         print(f"-> Successfully saved {output_pdf}")

# '''

# this fixes the title

# '''

# import xarray as xr
# import pandas as pd
# import numpy as np
# import matplotlib
# matplotlib.use('Agg') # Crucial for running on NCCS Discover without a display
# import matplotlib.pyplot as plt
# import matplotlib.patches as patches
# import matplotlib.dates as mdates
# from matplotlib.ticker import FuncFormatter
# from matplotlib.gridspec import GridSpec
# from matplotlib.backends.backend_pdf import PdfPages
# import warnings
# import os
# warnings.filterwarnings('ignore')

# # ==========================================
# # 0. CACHE & HELPERS
# # ==========================================
# SEASONAL_BG_CACHE = {}

# def get_precomputed_ashrae_background(nc_path, target_date_str):
#     target_date = pd.to_datetime(target_date_str)
#     season_code = 'DJF' if target_date.month in [12, 1, 2] else 'MAM' if target_date.month in [3, 4, 5] else 'JJA' if target_date.month in [6, 7, 8] else 'SON'
#     cache_key = (nc_path, season_code)

#     if cache_key not in SEASONAL_BG_CACHE:
#         print(f"    -> [Cache Miss] Pre-computing {season_code} ASHRAE background (Runs ONLY ONCE per state/season!)")
#         with xr.open_dataset(nc_path) as ds:
#             ds_season = ds.isel(time=(ds['time'].dt.season == season_code))
#             day_t = ds_season['DayTime_Avg_Tair'].values.flatten()
#             day_q = ds_season['DayTime_Avg_Qair'].values.flatten()
#             day_p = ds_season['DayTime_Avg_PSurf'].values.flatten()
#             night_t = ds_season['NightTime_Avg_Tair'].values.flatten()
#             night_q = ds_season['NightTime_Avg_Qair'].values.flatten()
#             night_p = ds_season['NightTime_Avg_PSurf'].values.flatten()
        
#         day_rh = calc_rh(day_t, day_q, day_p)
#         night_rh = calc_rh(night_t, night_q, night_p)
        
#         d_valid = np.isfinite(day_t) & np.isfinite(day_rh)
#         n_valid = np.isfinite(night_t) & np.isfinite(night_rh)
        
#         bins, rng = [50, 50], [[-15, 50], [0, 100]]
#         day_H, xedges, yedges = np.histogram2d(day_t[d_valid], day_rh[d_valid], bins=bins, range=rng)
#         night_H, _, _ = np.histogram2d(night_t[n_valid], night_rh[n_valid], bins=bins, range=rng)
        
#         SEASONAL_BG_CACHE[cache_key] = {'day_H': day_H, 'night_H': night_H, 'xedges': xedges, 'yedges': yedges}
        
#     return SEASONAL_BG_CACHE[cache_key]

# def calc_sat_vapor_pressure(t_celsius): return 611.2 * np.exp((17.67 * t_celsius) / (t_celsius + 243.5))
# def calc_rh(t_air, q_air, p_surf):
#     w = q_air / (1.0 - q_air)
#     e = (w * p_surf) / (0.622 + w)
#     return np.clip((e / calc_sat_vapor_pressure(t_air)) * 100.0, 0, 100)

# def get_ashrae_bounds(t_min, t_max, rh_min, rh_max, dp_min, dp_max):
#     t_grid = np.linspace(t_min, t_max, 200)
#     vp_sat_grid = calc_sat_vapor_pressure(t_grid)
#     return t_grid, np.maximum(rh_min, (calc_sat_vapor_pressure(dp_min)/vp_sat_grid)*100), np.minimum(rh_max, (calc_sat_vapor_pressure(dp_max)/vp_sat_grid)*100)

# def get_max_enthalpy(t_max, dp_max):
#     vp = calc_sat_vapor_pressure(dp_max)
#     w = 0.622 * vp / (101325 - vp)
#     return 1.006 * t_max + w * (2501 + 1.86 * t_max)

# ASHRAE_CLASSES = [
#     {'name': 'A4', 't': (5, 45), 'rh': (8, 90), 'dp': (-12, 24), 'color': 'lightgreen', 'alpha': 0.05},
#     {'name': 'A3', 't': (5, 40), 'rh': (8, 85), 'dp': (-12, 24), 'color': 'limegreen', 'alpha': 0.05},
#     {'name': 'A2', 't': (10, 35), 'rh': (8, 80), 'dp': (-12, 21), 'color': 'forestgreen', 'alpha': 0.05},
#     {'name': 'A1', 't': (15, 32), 'rh': (8, 80), 'dp': (-12, 17), 'color': 'darkgreen', 'alpha': 0.05}
# ]

# # ==========================================
# # 1. STATS COMPUTATION
# # ==========================================
# def compute_threshold_stats(daily_path, hourly_path, thresh_path, target_date_str, dc_lat, dc_lon, is_cold=False):
#     target_date = pd.to_datetime(target_date_str)
#     start_date = target_date - pd.Timedelta(days=14)
#     end_date_full = target_date + pd.Timedelta(hours=23) 
    
#     ds_hourly = xr.open_dataset(hourly_path)
#     ds_thresh = xr.open_dataset(thresh_path)
    
#     hourly_data = ds_hourly.sel(lat=dc_lat, lon=dc_lon, method='nearest').sel(time=slice(start_date, end_date_full)).load()
#     history_data = hourly_data.sel(time=slice(start_date, target_date - pd.Timedelta(hours=1)))
#     enth_history = history_data.enthalpy.values
    
#     month_str = target_date.strftime('%Y-%m')

#     # Assign threshold quantile dynamically: 98th for warm, 2nd for cold
#     target_quantile = 0.02 if is_cold else 0.98
#     monthly_thresh = ds_thresh.sel(lat=dc_lat, lon=dc_lon, quantile=target_quantile, method='nearest').sel(time=month_str).mean(dim='time')

#     day_t = float(monthly_thresh.DayTime_Avg_enthalpy_thresholds.values)
#     night_t = float(monthly_thresh.NightTime_Avg_enthalpy_thresholds.values)
    
#     stats = {'day_val': day_t, 'night_val': night_t, 'day_hours': 0, 'day_cross': 0, 'night_hours': 0, 'night_cross': 0, 'day_max_sustained': 0, 'night_max_sustained': 0}
    
#     # 1. Calculate 14-Day Event Crossings & Sustained Hours
#     if len(enth_history) > 0:
#         enth_diff = np.diff(enth_history)
        
#         # If cold event, track the max drop (most negative value). If warm, max jump.
#         if is_cold:
#             stats['max_hourly_jump'] = float(np.min(enth_diff)) if len(enth_diff) > 0 else 0.0
#         else:
#             stats['max_hourly_jump'] = float(np.max(enth_diff)) if len(enth_diff) > 0 else 0.0
            
#         for thresh, prefix in [(day_t, 'day'), (night_t, 'night')]:
#             # Cross logic: 'above' threshold for warm, 'below' threshold for cold
#             if is_cold:
#                 event_active = (enth_history < thresh).astype(int)
#             else:
#                 event_active = (enth_history > thresh).astype(int)
                
#             stats[f'{prefix}_hours'] = int(np.sum(event_active))
            
#             crossings = np.sum(np.diff(event_active) == 1)
#             if event_active[0] == 1: crossings += 1 
#             stats[f'{prefix}_cross'] = int(crossings)
            
#             padded = np.pad(event_active, (1, 1), mode='constant')
#             starts = np.where(np.diff(padded) == 1)[0]
#             ends = np.where(np.diff(padded) == -1)[0]
#             lengths = ends - starts
#             stats[f'{prefix}_max_sustained'] = int(np.max(lengths)) if len(lengths) > 0 else 0

#     # 2. Hourly Surges (Max - Min Enthalpy)
#     day_before_start = target_date - pd.Timedelta(days=1)
#     day_before_end = target_date - pd.Timedelta(hours=1)
#     enth_day_before = hourly_data.sel(time=slice(day_before_start, day_before_end)).enthalpy.values
    
#     if len(enth_day_before) > 0:
#         stats['surge_day_before'] = float(np.max(enth_day_before) - np.min(enth_day_before))
#     else:
#         stats['surge_day_before'] = 0.0
        
#     day_of_end = target_date + pd.Timedelta(hours=23)
#     enth_day_of = hourly_data.sel(time=slice(target_date, day_of_end)).enthalpy.values
    
#     if len(enth_day_of) > 0:
#         stats['surge_day_of'] = float(np.max(enth_day_of) - np.min(enth_day_of))
#     else:
#         stats['surge_day_of'] = 0.0
            
#     ds_hourly.close(); ds_thresh.close()
#     return stats

# # ==========================================
# # 2. PLOTTING FUNCTIONS (INDIVIDUAL & SUMMARY)
# # ==========================================
# def plot_datacenter_heat_map_tx(ax, target_date, df, ds_path, dc_id=None, is_summary=False, dc_list=None, is_cold=False):
#     target_dc = df[df['id'] == dc_id] if not is_summary else df[df['id'] == dc_list[0]]
#     if target_dc.empty: return
        
#     state_abb = target_dc['state_abb'].values[0]
#     state_dcs = df[df['state_abb'] == state_abb]
#     aws_operators = ['Amazon Web Services', 'AWS', 'Amazon']
#     aws_dcs = state_dcs[state_dcs['operator'].isin(aws_operators)]
#     non_aws_dcs = state_dcs[~state_dcs['operator'].isin(aws_operators)]

#     ds = xr.open_dataset(ds_path)
#     try: day_temp = ds.sel(time=target_date)['DayTime_Avg_Tair']
#     except KeyError: ds.close(); return

#     # Dynamically set title based on heat vs cold
#     event_type = "Cold" if is_cold else "Heat"
#     title = f"{event_type} Analysis ({target_date})" if not is_summary else f"Regional {event_type} Map - ALL DCs ({target_date})"
#     ax.set_title(title, fontsize=12, fontweight='bold')

#     # Dynamically set colormap: Blue for cold, Red/Orange for heat
#     cmap_choice = 'Blues_r' if is_cold else 'YlOrRd'
#     temp_plot = ax.pcolormesh(ds.lon, ds.lat, day_temp, cmap=cmap_choice, shading='auto', alpha=0.85)
    
#     cbar = plt.colorbar(temp_plot, ax=ax, fraction=0.046, pad=0.04)
#     cbar.set_label('Avg Daytime Temp (°C)', fontsize=10)

#     ax.scatter(non_aws_dcs['lon'], non_aws_dcs['lat'], c='grey', s=20, alpha=0.7, edgecolor='whitesmoke', linewidth=0.5, zorder=3)
#     ax.scatter(aws_dcs['lon'], aws_dcs['lat'], c='black', s=40, marker='^', edgecolor='white', linewidth=0.8, zorder=4)

#     if not is_summary and dc_id:
#         t_lat, t_lon = target_dc['lat'].values[0], target_dc['lon'].values[0]
#         ax.add_patch(patches.Rectangle((t_lon - 0.04, t_lat - 0.04), 0.08, 0.08, linewidth=2.5, edgecolor='purple', facecolor='none', zorder=6))

#     def format_lon(x, pos): return f"{abs(x):g}°W" if x < 0 else f"{x:g}°E"
#     def format_lat(x, pos): return f"{x:g}°N" if x > 0 else f"{abs(x):g}°S"
#     ax.xaxis.set_major_formatter(FuncFormatter(format_lon))
#     ax.yaxis.set_major_formatter(FuncFormatter(format_lat))
#     ax.tick_params(axis='both', labelsize=8)
#     ax.set_xlim(ds.lon.min().values, ds.lon.max().values)
#     ax.set_ylim(ds.lat.min().values, ds.lat.max().values)
#     ax.grid(True, linestyle=':', color='black', alpha=0.3, zorder=1)
#     ds.close()

# def plot_failure_event_with_baselines(axes, ds_path, thresh_path, target_date_str, df, dc_id=None, is_summary=False, dc_list=None, is_cold=False):
#     ax1, ax2, ax3 = axes
#     target_date = pd.to_datetime(target_date_str)
#     start_date = target_date - pd.Timedelta(days=14)
#     end_date = target_date + pd.Timedelta(days=3)
#     month_str = target_date.strftime('%Y-%m')

#     ds = xr.open_dataset(ds_path)
#     ds_thresh = xr.open_dataset(thresh_path)
    
#     target_quantile = 0.02 if is_cold else 0.98

#     if is_summary:
#         dc_infos = df[df['id'].isin(dc_list)]
#         lats, lons = xr.DataArray(dc_infos['lat'].values, dims='points'), xr.DataArray(dc_infos['lon'].values, dims='points')
#         event_data = ds.sel(lat=lats, lon=lons, method='nearest').sel(time=slice(start_date, end_date))
#         m_data = event_data.mean(dim='points')
#         s_data = event_data.std(dim='points')
#         times = m_data.time.values
#     else:
#         dc_lat, dc_lon = df[df['id'] == dc_id]['lat'].values[0], df[df['id'] == dc_id]['lon'].values[0]
#         event_data = ds.sel(lat=dc_lat, lon=dc_lon, method='nearest').sel(time=slice(start_date, end_date))
#         m_data = event_data 
#         times = event_data.time.values
#         monthly_thresh = ds_thresh.sel(lat=dc_lat, lon=dc_lon, quantile=target_quantile, method='nearest').sel(time=month_str).mean(dim='time')

#     day_times = times + pd.Timedelta(hours=12)

#     # 1. Temp
#     ax1.plot(day_times, m_data.DayTime_Avg_Tair, label='Day Avg', color='darkorange', linewidth=2)
#     ax1.plot(times, m_data.NightTime_Avg_Tair, label='Night Avg', color='purple', linewidth=2)
    
#     if is_summary:
#         ax1.fill_between(day_times, m_data.DayTime_Avg_Tair - s_data.DayTime_Avg_Tair, m_data.DayTime_Avg_Tair + s_data.DayTime_Avg_Tair, color='darkorange', alpha=0.5)
#         ax1.fill_between(times, m_data.NightTime_Avg_Tair - s_data.NightTime_Avg_Tair, m_data.NightTime_Avg_Tair + s_data.NightTime_Avg_Tair, color='purple', alpha=0.5)
#     else:
#         ax1.plot(day_times, event_data.DayTime_Tair_max, label='Day Max', color='firebrick', linestyle='--', alpha=0.5)
#         ax1.plot(times, event_data.NightTime_Tair_max, label='Night Max', color='indigo', linestyle='--', alpha=0.5)
    
#     ax1.set_ylabel('Temp (°C)', fontsize=9)
#     ax1.set_title('Daily Build-up (14 Days Prior)' if not is_summary else 'Statewide Daily Build-up (Mean ± 1 SD)', fontsize=12, fontweight='bold')
#     ax1.legend(loc='upper left', ncol=2 if not is_summary else 1, fontsize=7)
    
#     ax_min, ax_max = (-15, 25) if is_cold else (10, 50)
#     ax1.set_ylim(ax_min, ax_max); ax1.grid(True, alpha=0.3)

#     # 2. Enthalpy
#     ax2.plot(day_times, m_data.DayTime_Avg_enthalpy, color='darkorange', linewidth=2, label='Day Enthalpy')
#     ax2.plot(times, m_data.NightTime_Avg_enthalpy, color='purple', linewidth=2, label='Night Enthalpy')
    
#     if is_summary:
#         ax2.fill_between(day_times, m_data.DayTime_Avg_enthalpy - s_data.DayTime_Avg_enthalpy, m_data.DayTime_Avg_enthalpy + s_data.DayTime_Avg_enthalpy, color='darkorange', alpha=0.5)
#         ax2.fill_between(times, m_data.NightTime_Avg_enthalpy - s_data.NightTime_Avg_enthalpy, m_data.NightTime_Avg_enthalpy + s_data.NightTime_Avg_enthalpy, color='purple', alpha=0.5)
        
#         monthly_t_all = ds_thresh.sel(lat=lats, lon=lons, method='nearest').sel(time=month_str).mean(dim='time')
        
#         try:
#             q_d = monthly_t_all.sel(quantile=target_quantile)
#             d_m, d_s = q_d.DayTime_Avg_enthalpy_thresholds.mean(dim='points').values, q_d.DayTime_Avg_enthalpy_thresholds.std(dim='points').values
#             n_m, n_s = q_d.NightTime_Avg_enthalpy_thresholds.mean(dim='points').values, q_d.NightTime_Avg_enthalpy_thresholds.std(dim='points').values
            
#             ax2.axhline(d_m, color='red' if not is_cold else 'deepskyblue', linestyle='-.', alpha=0.7, label=f'{int(target_quantile*100)}th Pct (Day)')
#             ax2.axhspan(d_m - d_s, d_m + d_s, color='red' if not is_cold else 'deepskyblue', alpha=0.15)
#             ax2.axhline(n_m, color='indigo' if not is_cold else 'blue', linestyle='-.', alpha=0.7, label=f'{int(target_quantile*100)}th Pct (Night)')
#             ax2.axhspan(n_m - n_s, n_m + n_s, color='indigo' if not is_cold else 'blue', alpha=0.15)
#         except: pass
            
#     else:
#         ax2.axhline(monthly_thresh.DayTime_Avg_enthalpy_thresholds.values, color='firebrick' if not is_cold else 'deepskyblue', linestyle='-.', linewidth=1.5, label=f'{int(target_quantile*100)}th Pct (Day)')
#         ax2.axhline(monthly_thresh.NightTime_Avg_enthalpy_thresholds.values, color='indigo' if not is_cold else 'blue', linestyle='-.', linewidth=1.5, label=f'{int(target_quantile*100)}th Pct (Night)')
        
#     for ac in ASHRAE_CLASSES:
#         h_max = get_max_enthalpy(ac['t'][1], ac['dp'][1])
#         ax2.axhline(h_max, color=ac['color'], linestyle=':', linewidth=1.5, label=f"ASHRAE {ac['name']} Max")
        
#     ax2.set_ylabel('Enthalpy (kJ/kg)', fontsize=9)
#     ax2.legend(loc='upper left', ncol=4, fontsize=6)
    
#     ax_min_e, ax_max_e = (-10, 50) if is_cold else (20, 95)
#     ax2.set_ylim(ax_min_e, ax_max_e)
#     ax2.grid(True, alpha=0.3)

#     # 3. Humidity
#     ax3.plot(day_times, m_data.DayTime_Avg_Qair, color='darkorange', linewidth=2)
#     ax3.plot(times, m_data.NightTime_Avg_Qair, color='purple', linewidth=2)
    
#     if is_summary:
#         ax3.fill_between(day_times, m_data.DayTime_Avg_Qair - s_data.DayTime_Avg_Qair, m_data.DayTime_Avg_Qair + s_data.DayTime_Avg_Qair, color='darkorange', alpha=0.5)
#         ax3.fill_between(times, m_data.NightTime_Avg_Qair - s_data.NightTime_Avg_Qair, m_data.NightTime_Avg_Qair + s_data.NightTime_Avg_Qair, color='purple', alpha=0.5)
        
#     ax3.set_ylabel('Qair (kg/kg)', fontsize=9)
#     ax3.set_ylim(0.0, 0.02); ax3.grid(True, alpha=0.3)

#     for ax in axes: 
#         ax.axvspan(target_date, target_date + pd.Timedelta(days=1), color='red' if not is_cold else 'cyan', alpha=0.15)
        
#     ax3.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
#     ds.close(); ds_thresh.close()

# def plot_hourly_failure_event(axes, hourly_path, thresh_path, target_date_str, df, dc_id=None, is_summary=False, dc_list=None, is_cold=False):
#     ax1, ax2, ax3 = axes
#     target_date = pd.to_datetime(target_date_str)
#     start_date = target_date - pd.Timedelta(days=14)
#     end_date = target_date + pd.Timedelta(days=3)
#     month_str = target_date.strftime('%Y-%m')
    
#     target_quantile = 0.02 if is_cold else 0.98

#     ds_hourly, ds_thresh = xr.open_dataset(hourly_path), xr.open_dataset(thresh_path)

#     if is_summary:
#         dc_infos = df[df['id'].isin(dc_list)]
#         lats, lons = xr.DataArray(dc_infos['lat'].values, dims='points'), xr.DataArray(dc_infos['lon'].values, dims='points')
#         event_data = ds_hourly.sel(lat=lats, lon=lons, method='nearest').sel(time=slice(start_date, end_date)).load()
#         m_data, s_data = event_data.mean(dim='points'), event_data.std(dim='points')
#         times = m_data.time.values
#     else:
#         dc_lat, dc_lon = df[df['id'] == dc_id]['lat'].values[0], df[df['id'] == dc_id]['lon'].values[0]
#         event_data = ds_hourly.sel(lat=dc_lat, lon=dc_lon, method='nearest').sel(time=slice(start_date, end_date)).load()
#         m_data = event_data
#         times = event_data.time.values
#         monthly_thresh = ds_thresh.sel(lat=dc_lat, lon=dc_lon, quantile=target_quantile, method='nearest').sel(time=month_str).mean(dim='time')

#     lc = 'teal' if not is_cold else 'royalblue'
    
#     # 1. Hourly Temp
#     ax1.plot(times, m_data.Tair_C, color=lc, linewidth=1.5)
#     if is_summary: ax1.fill_between(times, m_data.Tair_C - s_data.Tair_C, m_data.Tair_C + s_data.Tair_C, color=lc, alpha=0.5)
#     ax1.set_ylabel('Temp (°C)', fontsize=9)
#     ax1.set_title('Hourly Fluctuations (14 Days Prior)' if not is_summary else 'Statewide Hourly Build-up (Mean ± 1 SD)', fontsize=12, fontweight='bold')
    
#     ax_min, ax_max = (-15, 25) if is_cold else (10, 50)
#     ax1.set_ylim(ax_min, ax_max); ax1.grid(True, alpha=0.3)

#     # 2. Hourly Enthalpy
#     ax2.plot(times, m_data.enthalpy, color=lc, linewidth=1.5)
#     if is_summary:
#         ax2.fill_between(times, m_data.enthalpy - s_data.enthalpy, m_data.enthalpy + s_data.enthalpy, color=lc, alpha=0.5)
#         monthly_t_all = ds_thresh.sel(lat=lats, lon=lons, method='nearest').sel(time=month_str).mean(dim='time')
#         try:
#             q_d = monthly_t_all.sel(quantile=target_quantile)
#             d_m, d_s = q_d.DayTime_Avg_enthalpy_thresholds.mean(dim='points').values, q_d.DayTime_Avg_enthalpy_thresholds.std(dim='points').values
#             n_m, n_s = q_d.NightTime_Avg_enthalpy_thresholds.mean(dim='points').values, q_d.NightTime_Avg_enthalpy_thresholds.std(dim='points').values
            
#             ax2.axhspan(d_m - d_s, d_m + d_s, color='red' if not is_cold else 'deepskyblue', alpha=0.15)
#             ax2.axhline(d_m, color='red' if not is_cold else 'deepskyblue', linestyle='-.', alpha=0.7)
#             ax2.axhspan(n_m - n_s, n_m + n_s, color='indigo' if not is_cold else 'blue', alpha=0.15)
#             ax2.axhline(n_m, color='indigo' if not is_cold else 'blue', linestyle='-.', alpha=0.7)
#         except: pass
        
#         for ac in ASHRAE_CLASSES:
#             h_max = get_max_enthalpy(ac['t'][1], ac['dp'][1])
#             ax2.axhline(h_max, color=ac['color'], linestyle=':', linewidth=1.5)
#     else:
#         ax2.axhline(monthly_thresh.DayTime_Avg_enthalpy_thresholds.values, color='firebrick' if not is_cold else 'deepskyblue', linestyle='-.', linewidth=1.5)
#         ax2.axhline(monthly_thresh.NightTime_Avg_enthalpy_thresholds.values, color='midnightblue' if not is_cold else 'blue', linestyle='-.', linewidth=1.5)
        
#     ax2.set_ylabel('Enthalpy', fontsize=9)
#     ax_min_e, ax_max_e = (-10, 50) if is_cold else (20, 95)
#     ax2.set_ylim(ax_min_e, ax_max_e); ax2.grid(True, alpha=0.3)

#     # 3. Hourly Humidity
#     ax3.plot(times, m_data.Qair, color=lc, linewidth=1.5)
#     if is_summary: ax3.fill_between(times, m_data.Qair - s_data.Qair, m_data.Qair + s_data.Qair, color=lc, alpha=0.5)
#     ax3.set_ylabel('Qair', fontsize=9); ax3.set_ylim(0.0, 0.02); ax3.grid(True, alpha=0.3)

#     for ax in axes: ax.axvspan(target_date, target_date + pd.Timedelta(days=1), color='red' if not is_cold else 'cyan', alpha=0.15)
#     ax3.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
#     ds_hourly.close(); ds_thresh.close()
            

# def plot_rh_seasonal_envelope(axes, nc_path, target_date_str, df, dc_id=None, is_summary=False, dc_list=None):
#     ax1, ax2 = axes
#     bg_data = get_precomputed_ashrae_background(nc_path, target_date_str)
    
#     with xr.open_dataset(nc_path) as ds:
#         if is_summary:
#             dc_infos = df[df['id'].isin(dc_list)]
#             lats, lons = xr.DataArray(dc_infos['lat'].values, dims='points'), xr.DataArray(dc_infos['lon'].values, dims='points')
#             tgt_ds = ds.sel(lat=lats, lon=lons, method='nearest').sel(time=target_date_str)
            
#             tgt_day_t = tgt_ds['DayTime_Avg_Tair'].values
#             tgt_day_rh = calc_rh(tgt_day_t, tgt_ds['DayTime_Avg_Qair'].values, tgt_ds['DayTime_Avg_PSurf'].values)
#             dt_m, dt_s, dr_m, dr_s = np.nanmean(tgt_day_t), np.nanstd(tgt_day_t), np.nanmean(tgt_day_rh), np.nanstd(tgt_day_rh)

#             tgt_nt_t = tgt_ds['NightTime_Avg_Tair'].values
#             tgt_nt_rh = calc_rh(tgt_nt_t, tgt_ds['NightTime_Avg_Qair'].values, tgt_ds['NightTime_Avg_PSurf'].values)
#             nt_m, nt_s, nr_m, nr_s = np.nanmean(tgt_nt_t), np.nanstd(tgt_nt_t), np.nanmean(tgt_nt_rh), np.nanstd(tgt_nt_rh)
#             found_target = True
#         else:
#             dc_info = df[df['id'] == dc_id]
#             if dc_info.empty: return
#             try:
#                 tgt_ds = ds.sel(lat=dc_info['lat'].values[0], lon=dc_info['lon'].values[0], method='nearest').sel(time=target_date_str)
#                 found_target, tgt_day_t = True, tgt_ds['DayTime_Avg_Tair'].item()
#                 tgt_day_rh = calc_rh(tgt_day_t, tgt_ds['DayTime_Avg_Qair'].item(), tgt_ds['DayTime_Avg_PSurf'].item())
#                 tgt_night_t = tgt_ds['NightTime_Avg_Tair'].item()
#                 tgt_night_rh = calc_rh(tgt_night_t, tgt_ds['NightTime_Avg_Qair'].item(), tgt_ds['NightTime_Avg_PSurf'].item())
#             except: found_target = False

#     def format_panel(ax, H, xedges, yedges, title):
#         H_masked = np.ma.masked_where(H < 1, H)
#         ax.pcolormesh(xedges, yedges, H_masked.T, cmap='inferno', alpha=0.9, zorder=1, rasterized=True)
#         for ac in ASHRAE_CLASSES:
#             t_grid, b_bnd, t_bnd = get_ashrae_bounds(*ac['t'], *ac['rh'], *ac['dp'])
#             ax.fill_between(t_grid, b_bnd, t_bnd, color=ac['color'], alpha=ac['alpha'], zorder=2)
#             ax.plot(t_grid, t_bnd, color=ac['color'], linewidth=1, zorder=3)
#             ax.plot(t_grid, b_bnd, color=ac['color'], linewidth=1, zorder=3)
#             ax.plot([t_grid[0], t_grid[0]], [b_bnd[0], t_bnd[0]], color=ac['color'], linewidth=1.5, zorder=3)
#             ax.plot([t_grid[-1], t_grid[-1]], [b_bnd[-1], t_bnd[-1]], color=ac['color'], linewidth=1.5, zorder=3)
#         ax.set_title(title, fontsize=12, fontweight='bold')
#         ax.set_xlim(-15, 50); ax.set_ylim(0, 100); ax.grid(alpha=0.3, linestyle='--')
#         for i, t in enumerate([25, 30, 35, 40]): ax.text(t, 15, f'A{i+1}', color='darkgreen', fontsize=5, fontweight='bold')

#     format_panel(ax1, bg_data['day_H'], bg_data['xedges'], bg_data['yedges'], "ASHRAE (Daytime)")
#     ax1.set_xlabel('Temp (°C)', fontsize=9); ax1.set_ylabel('Relative Humidity (%)', fontsize=9)
#     if found_target: 
#         if is_summary: ax1.errorbar(dt_m, dr_m, xerr=dt_s, yerr=dr_s, fmt='*', color='#9f00ff', markersize=15, capsize=3, zorder=5)
#         else: ax1.scatter(tgt_day_t, tgt_day_rh, color='#9f00ff', s=150, marker='*', zorder=5)

#     format_panel(ax2, bg_data['night_H'], bg_data['xedges'], bg_data['yedges'], "ASHRAE (Nighttime)")
#     ax2.set_xlabel('Temp (°C)', fontsize=9)
#     if found_target: 
#         if is_summary: ax2.errorbar(nt_m, nr_m, xerr=nt_s, yerr=nr_s, fmt='*', color='#9f00ff', markersize=15, capsize=3, zorder=5)
#         else: ax2.scatter(tgt_night_t, tgt_night_rh, color='#9f00ff', s=150, marker='*', zorder=5)


# # ==========================================
# # 3. PDF GENERATION LOGIC 
# # ==========================================
# def draw_table(ax_table, stats_input, title, is_summary=False, is_cold=False):
#     if is_summary:
#         def get_ms(key, prefix=""):
#             vals = [s[key] for s in stats_input if np.isfinite(s[key])]
#             return f"{prefix}{np.nanmean(vals):.1f} ± {np.nanstd(vals):.1f}" if vals else "N/A"
        
#         def get_der_ms(num_key, den_key):
#             vals = [s[num_key]/s[den_key] for s in stats_input if s[den_key] > 0]
#             return f"{np.nanmean(vals):.1f} ± {np.nanstd(vals):.1f}" if vals else "0.0 ± 0.0"

#         d_val = get_ms('day_val')
#         n_val = get_ms('night_val')
#         d_cross = get_ms('day_cross')
#         d_hours = get_ms('day_hours')
#         d_avg = get_der_ms('day_hours', 'day_cross')
#         d_sust = get_ms('day_max_sustained')
        
#         n_cross = get_ms('night_cross')
#         n_hours = get_ms('night_hours')
#         n_avg = get_der_ms('night_hours', 'night_cross')
#         n_sust = get_ms('night_max_sustained')
        
#         s_before = get_ms('surge_day_before')
#         s_of = get_ms('surge_day_of')
        
#     else:
#         stats = stats_input
#         d_val = f"{stats['day_val']:.1f}" if np.isfinite(stats['day_val']) else "N/A"
#         n_val = f"{stats['night_val']:.1f}" if np.isfinite(stats['night_val']) else "N/A"
        
#         d_cross = f"{stats['day_cross']:.0f}"
#         d_hours = f"{stats['day_hours']:.0f}"
#         d_avg = f"{stats['day_hours'] / stats['day_cross']:.1f}" if stats['day_cross'] > 0 else "0.0"
#         d_sust = f"{stats['day_max_sustained']:.1f}"
        
#         n_cross = f"{stats['night_cross']:.0f}"
#         n_hours = f"{stats['night_hours']:.0f}"
#         n_avg = f"{stats['night_hours'] / stats['night_cross']:.1f}" if stats['night_cross'] > 0 else "0.0"
#         n_sust = f"{stats['night_max_sustained']:.1f}"
        
#         s_before = f"{stats['surge_day_before']:.1f}"
#         s_of = f"{stats['surge_day_of']:.1f}"

#     table_data = [
#         ['Daytime', d_val, d_cross, d_hours, d_avg, d_sust, s_before, s_of],
#         ['Nighttime', n_val, n_cross, n_hours, n_avg, n_sust, s_before, s_of]
#     ]
    
#     # Text changes dynamically for cold events 
#     status_text = "Below" if is_cold else "Exceeded"
#     col_labels = [
#         'Period', 'Threshold \n (kJ/kg)', 'Events \n (Crossings)', f'Total Hours \n {status_text}', 
#         'Avg Hours / \n Event', 'Max Sustained \n Hours (Peak)', 'Day Before \n Range \n (Max-Min)', 'Day Of \n Range \n  (Max-Min)'
#     ]

#     ax_table.set_title(title, fontsize=10, fontweight='bold', pad=5)
#     table = ax_table.table(cellText=table_data, colLabels=col_labels, loc='center', cellLoc='center', bbox=[0, 0, 1, 1])
#     table.auto_set_font_size(False); table.set_fontsize(6)
    
#     for (i, j), cell in table.get_celld().items():
#         if i == 0: 
#             cell.set_text_props(weight='bold', color='white')
#             cell.set_facecolor('#4c4c4c')
#             cell.set_height(0.45) 
#         else: 
#             cell.set_facecolor('#f2f2f2' if i % 2 == 0 else 'white')
#             cell.set_height(0.275) 


# def get_file_paths(state_abb):
#     if state_abb == 'VA':
#         return ('/discover/nobackup/cmbreen/datacenters/virginia_hourly/va_Daily_DayNight_Summary_CORRECTED.nc',
#                 '/discover/nobackup/cmbreen/datacenters/virginia_pure_hourly/va_Pure_Hourly_Summary_FIXED.nc',
#                 '/discover/nobackup/cmbreen/datacenters/virginia_hourly/va_daynight_threshold.nc')
#     return ('/discover/nobackup/cmbreen/datacenters/texas_hourly/tx_Daily_DayNight_Summary_CORRECTED.nc',
#             '/discover/nobackup/cmbreen/datacenters/texas_pure_hourly/tx_Pure_Hourly_Summary_FIXED.nc',
#             '/discover/nobackup/cmbreen/datacenters/texas_hourly/tx_daynight_threshold.nc')

# def generate_master_panel(pdf, target_date, df, state_abb, dc_id=None, is_summary=False, dc_list=None, all_stats=None, is_cold=False):
#     daily_nc, hourly_nc, thresh_nc = get_file_paths(state_abb)
#     fig = plt.figure(figsize=(16, 9), dpi=150)
#     gs = GridSpec(2, 2, figure=fig, width_ratios=[1, 1.2], height_ratios=[1, 1], wspace=0.15, hspace=0.25)
    
#     if is_summary:
#         fig.suptitle(f"STATEWIDE SUMMARY DASHBOARD | State: {state_abb} | Target Date: {target_date}", fontsize=18, fontweight='bold', y=0.96)
#     else:
#         operator = df[df['id'] == dc_id]['operator'].values[0]
#         # In case operator is NaN, try name
#         if pd.isna(operator): operator = df[df['id'] == dc_id]['name'].values[0]
#         fig.suptitle(f"Datacenter Operations Dashboard | ID: {dc_id} ({operator}) | Target Date: {target_date}", fontsize=18, fontweight='bold', y=0.96)

#     # 1. Top Left (Map & Table)
#     gs_left = gs[0, 0].subgridspec(2, 2, height_ratios=[2.5, 1], width_ratios=[0.85, 0.15], hspace=0.4)
#     ax_map = fig.add_subplot(gs_left[0, 0]); ax_table = fig.add_subplot(gs_left[1, :]); ax_table.axis('off')
    
#     plot_datacenter_heat_map_tx(ax_map, target_date, df, daily_nc, dc_id=dc_id, is_summary=is_summary, dc_list=dc_list, is_cold=is_cold)

#     if is_summary:
#         surge_vals = [s['max_hourly_jump'] for s in all_stats if 'max_hourly_jump' in s]
#         max_surge_m = np.nanmean(surge_vals) if surge_vals else 0.0
#         max_surge_s = np.nanstd(surge_vals) if surge_vals else 0.0
        
#         # Uses explicit + formatting so positive jumps get a '+' and drops get a '-' automatically
#         title_str = f"Statewide Average - 14-Day Pre-Event Summary (Avg Max Hourly Change: {max_surge_m:+.1f} ± {max_surge_s:.1f} kJ/kg)"
#         draw_table(ax_table, all_stats, title_str, is_summary=True, is_cold=is_cold)
#     else:
#         dc_lat, dc_lon = df[df['id'] == dc_id]['lat'].values[0], df[df['id'] == dc_id]['lon'].values[0]
#         stats = compute_threshold_stats(daily_nc, hourly_nc, thresh_nc, target_date, dc_lat, dc_lon, is_cold=is_cold)
#         max_surge = stats.get('max_hourly_jump', 0.0)
        
#         draw_table(ax_table, stats, f"14-Day Pre-Event Summary (Max Hourly Change: {max_surge:+.1f} kJ/kg)", is_summary=False, is_cold=is_cold)

#     # 2. Top Right (Daily)
#     gs_daily = gs[0, 1].subgridspec(3, 1, hspace=0.1)
#     ax_d1, ax_d2, ax_d3 = fig.add_subplot(gs_daily[0, 0]), fig.add_subplot(gs_daily[1, 0]), fig.add_subplot(gs_daily[2, 0])
#     plt.setp(ax_d1.get_xticklabels(), visible=False); plt.setp(ax_d2.get_xticklabels(), visible=False)
#     plot_failure_event_with_baselines([ax_d1, ax_d2, ax_d3], daily_nc, thresh_nc, target_date, df, dc_id, is_summary, dc_list, is_cold=is_cold)

#     # 3. Bottom Left (ASHRAE)
#     gs_ashrae = gs[1, 0].subgridspec(1, 2, wspace=0.1)
#     ax_a1, ax_a2 = fig.add_subplot(gs_ashrae[0, 0]), fig.add_subplot(gs_ashrae[0, 1])
#     plt.setp(ax_a2.get_yticklabels(), visible=False)
#     plot_rh_seasonal_envelope([ax_a1, ax_a2], daily_nc, target_date, df, dc_id, is_summary, dc_list)

#     # 4. Bottom Right (Hourly)
#     gs_hourly = gs[1, 1].subgridspec(3, 1, hspace=0.1)
#     ax_h1, ax_h2, ax_h3 = fig.add_subplot(gs_hourly[0, 0]), fig.add_subplot(gs_hourly[1, 0]), fig.add_subplot(gs_hourly[2, 0])
#     plt.setp(ax_h1.get_xticklabels(), visible=False); plt.setp(ax_h2.get_xticklabels(), visible=False)
#     plot_hourly_failure_event([ax_h1, ax_h2, ax_h3], hourly_nc, thresh_nc, target_date, df, dc_id, is_summary, dc_list, is_cold=is_cold)

#     pdf.savefig(fig, bbox_inches='tight')
#     plt.close(fig)
#     return stats if not is_summary else None

# # ==========================================
# # 4. MAIN EXECUTION 
# # ==========================================
# if __name__ == "__main__":
#     df = pd.read_csv('~/INNOVATE/im3_open_source_data_center_atlas_v2026.02.09.csv')
    
#     tx_daily_nc = '/discover/nobackup/cmbreen/datacenters/texas_hourly/tx_Daily_DayNight_Summary_CORRECTED.nc'
#     with xr.open_dataset(tx_daily_nc) as ds_tx:
#         tx_min_lat, tx_max_lat = ds_tx.lat.min().item(), ds_tx.lat.max().item()
#         tx_min_lon, tx_max_lon = ds_tx.lon.min().item(), ds_tx.lon.max().item()
    
#     tx_df = df[(df['state_abb'] == 'TX') & (df['lat'] >= tx_min_lat) & (df['lat'] <= tx_max_lat) & (df['lon'] >= tx_min_lon) & (df['lon'] <= tx_max_lon)]
    
#     # -------------------------------------------------------------
#     # CREATE SPECIFIC DATACENTER LISTS
#     # -------------------------------------------------------------
#     # 1. Warm Event Default Lists (All TX, AWS VA)
#     tx_ids = tx_df['id'].tolist()
#     aws_ops = ['Amazon Web Services', 'AWS', 'Amazon']
#     va_ids = df[(df['state_abb'] == 'VA') & (df['operator'].isin(aws_ops))]['id'].tolist()

#     # 2. Cold Event Meta Lists (Meta TX, Meta VA)
#     # Checking both 'operator' and 'name' columns for "Meta" or "Facebook" (case-insensitive)
#     tx_meta_mask = tx_df['operator'].str.contains('meta|facebook', case=False, na=False) | \
#                    tx_df['name'].str.contains('meta|facebook', case=False, na=False)
#     tx_meta_ids = tx_df[tx_meta_mask]['id'].tolist()
    
#     va_meta_mask = (df['state_abb'] == 'VA') & \
#                    (df['operator'].str.contains('meta|facebook', case=False, na=False) | \
#                     df['name'].str.contains('meta|facebook', case=False, na=False))
#     va_meta_ids = df[va_meta_mask]['id'].tolist()

#     target_events = [
#         {"date": "2012-06-29", "state": "VA", "desc": "AWS_us-east-1"},
#         {"date": "2023-07-31", "state": "TX", "desc": "First_Major_Peak"},
#         {"date": "2023-08-10", "state": "TX", "desc": "Summer_2023_Peak"},
#         {"date": "2023-08-17", "state": "TX", "desc": "Late_Aug_Heatwave_1"},
#         {"date": "2023-08-24", "state": "TX", "desc": "Late_Aug_Heatwave_2"},
#         {"date": "2023-09-05", "state": "TX", "desc": "Sept_Heatwave"}, 
#         {"date": "2025-02-11", "state": "TX", "desc": "Feb_Cold_Snap"}, 
#         {"date": "2025-02-11", "state": "VA", "desc": "Feb_Cold_Snap"} 
#     ]

#     for event in target_events:
#         event_date, event_state, event_desc = event["date"], event["state"], event["desc"]
        
#         # Determine if this is a cold event based on the description
#         is_cold_event = 'Cold' in event_desc
        
#         # Determine which list of DCs to iterate over
#         if is_cold_event:
#             dc_list = va_meta_ids if event_state == 'VA' else tx_meta_ids
#         else:
#             dc_list = va_ids if event_state == 'VA' else tx_ids

#         # Safeguard just in case no datacenters are found
#         if not dc_list:
#             print(f"\nWARNING: No datacenters found for {event_state} on {event_date}. Skipping.")
#             continue

#         output_dir = "/discover/nobackup/cmbreen/datacenters/output_pdfs/" 
#         os.makedirs(output_dir, exist_ok=True) 

#         output_pdf = f"{output_dir}Datacenter_Panels_{event_state}_{event_date}_{event_desc}.pdf"
#         print(f"\n{'='*50}\nCreating {output_pdf} ({len(dc_list)} individual pages + 1 Summary)\n{'='*50}")
        
#         event_stats_list = []
#         with PdfPages(output_pdf) as pdf:
#             # 1. Generate Individual Panels
#             for i, dc_id in enumerate(dc_list):
#                 print(f"  [{i+1}/{len(dc_list)}] Processing DC {dc_id} on {event_date}...")
#                 try:
#                     stats = generate_master_panel(pdf, event_date, df, event_state, dc_id=dc_id, is_summary=False, is_cold=is_cold_event)
#                     if stats: event_stats_list.append(stats)
#                 except Exception as e:
#                     print(f"  -> ERROR plotting DC {dc_id}: {e}")
                    
#             # 2. Generate Final Statewide Summary Panel
#             if event_stats_list:
#                 print(f"  [+] Generating Statewide Summary Panel...")
#                 generate_master_panel(pdf, event_date, df, event_state, is_summary=True, dc_list=dc_list, all_stats=event_stats_list, is_cold=is_cold_event)

#         print(f"-> Successfully saved {output_pdf}")

'''

new updates

1. Updated Math (PI's Requests)

Added an Average: Calculates the normal 14-day average enthalpy.
New Surge (dH): Changed from daily swing (Max - Min) to absolute peak vs. normal (Peak minus Average).
24 & 48-Hour Windows: Now counts how many hours were worse than average in the 1 and 2 days right before the event.

2. Plot Fixes & Visuals

Missing Data: Added interpolation to seamlessly connect lines if NLDAS-3 data has missing hours.
Cold vs. Heat Mode: Automatically switches to blue colors and the 2nd percentile for cold events (stays red/98th for heat).
Better Labels: Changed "Qair" to "Specific Humidity (kg/kg)".
ASHRAE Star: Added a white outline to the purple star so it stands out.

3. Table & Title Clean-up

New Title: Now reads "Failure Analysis | ID: [ID] | Target Date...".
Simpler Table: Dropped the extra columns to only show what the PI asked for.
Smart Labels: Table headers auto-adjust based on the event (e.g., "Hrs > Avg" for heat vs. "Hrs < Avg" for cold).
Clearer Numbers: Added explicit + or - signs to the surge values and bumped up the font size.


'''

import xarray as xr
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg') # Crucial for running on NCCS Discover without a display
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter
from matplotlib.gridspec import GridSpec
from matplotlib.backends.backend_pdf import PdfPages
import warnings
import os
warnings.filterwarnings('ignore')

# Fix for Error 1 (Bottleneck missing module)
xr.set_options(use_bottleneck=False) 

# ==========================================
# 0. CACHE & HELPERS
# ==========================================
SEASONAL_BG_CACHE = {}

def get_precomputed_ashrae_background(nc_path, target_date_str):
    target_date = pd.to_datetime(target_date_str)
    season_code = 'DJF' if target_date.month in [12, 1, 2] else 'MAM' if target_date.month in [3, 4, 5] else 'JJA' if target_date.month in [6, 7, 8] else 'SON'
    cache_key = (nc_path, season_code)

    if cache_key not in SEASONAL_BG_CACHE:
        print(f"    -> [Cache Miss] Pre-computing {season_code} ASHRAE background (Runs ONLY ONCE per state/season!)")
        with xr.open_dataset(nc_path) as ds:
            ds = ds.drop_duplicates(dim='time') # FIX: Drop duplicates
            ds_season = ds.isel(time=(ds['time'].dt.season == season_code))
            day_t = ds_season['DayTime_Avg_Tair'].values.flatten()
            day_q = ds_season['DayTime_Avg_Qair'].values.flatten()
            day_p = ds_season['DayTime_Avg_PSurf'].values.flatten()
            night_t = ds_season['NightTime_Avg_Tair'].values.flatten()
            night_q = ds_season['NightTime_Avg_Qair'].values.flatten()
            night_p = ds_season['NightTime_Avg_PSurf'].values.flatten()
        
        day_rh = calc_rh(day_t, day_q, day_p)
        night_rh = calc_rh(night_t, night_q, night_p)
        
        d_valid = np.isfinite(day_t) & np.isfinite(day_rh)
        n_valid = np.isfinite(night_t) & np.isfinite(night_rh)
        
        bins, rng = [50, 50], [[-15, 50], [0, 100]]
        day_H, xedges, yedges = np.histogram2d(day_t[d_valid], day_rh[d_valid], bins=bins, range=rng)
        night_H, _, _ = np.histogram2d(night_t[n_valid], night_rh[n_valid], bins=bins, range=rng)
        
        SEASONAL_BG_CACHE[cache_key] = {'day_H': day_H, 'night_H': night_H, 'xedges': xedges, 'yedges': yedges}
        
    return SEASONAL_BG_CACHE[cache_key]

def calc_sat_vapor_pressure(t_celsius): return 611.2 * np.exp((17.67 * t_celsius) / (t_celsius + 243.5))
def calc_rh(t_air, q_air, p_surf):
    w = q_air / (1.0 - q_air)
    e = (w * p_surf) / (0.622 + w)
    return np.clip((e / calc_sat_vapor_pressure(t_air)) * 100.0, 0, 100)

def get_ashrae_bounds(t_min, t_max, rh_min, rh_max, dp_min, dp_max):
    t_grid = np.linspace(t_min, t_max, 200)
    vp_sat_grid = calc_sat_vapor_pressure(t_grid)
    return t_grid, np.maximum(rh_min, (calc_sat_vapor_pressure(dp_min)/vp_sat_grid)*100), np.minimum(rh_max, (calc_sat_vapor_pressure(dp_max)/vp_sat_grid)*100)

## max enthalpy ## 
def get_max_enthalpy(t_max, dp_max):
    vp = calc_sat_vapor_pressure(dp_max)
    w = 0.622 * vp / (101325 - vp)
    return 1.006 * t_max + w * (2501 + 1.86 * t_max)

ASHRAE_CLASSES = [
    {'name': 'A4', 't': (5, 45), 'rh': (8, 90), 'dp': (-12, 24), 'color': 'lightgreen', 'alpha': 0.05},
    {'name': 'A3', 't': (5, 40), 'rh': (8, 85), 'dp': (-12, 24), 'color': 'limegreen', 'alpha': 0.05},
    {'name': 'A2', 't': (10, 35), 'rh': (8, 80), 'dp': (-12, 21), 'color': 'forestgreen', 'alpha': 0.05},
    {'name': 'A1', 't': (15, 32), 'rh': (8, 80), 'dp': (-12, 17), 'color': 'darkgreen', 'alpha': 0.05}
]

# ==========================================
# 1. STATS COMPUTATION
# ==========================================
def compute_threshold_stats(daily_path, hourly_path, thresh_path, target_date_str, dc_lat, dc_lon, is_cold=False):
    target_date = pd.to_datetime(target_date_str)
    start_date = target_date - pd.Timedelta(days=14)
    end_date_full = target_date + pd.Timedelta(hours=23) 
    
    # FIX: Drop duplicates when loading hourly and thresh datasets
    ds_hourly = xr.open_dataset(hourly_path).drop_duplicates(dim='time')
    ds_thresh = xr.open_dataset(thresh_path).drop_duplicates(dim='time')
    
    hourly_data = ds_hourly.sel(lat=dc_lat, lon=dc_lon, method='nearest').sel(time=slice(start_date, end_date_full)).load()
    history_data = hourly_data.sel(time=slice(start_date, target_date - pd.Timedelta(hours=1)))
    enth_history = history_data.enthalpy.values
    
    # Calculate the baseline average prior to the event for dH math
    avg_prior = float(np.mean(enth_history)) if len(enth_history) > 0 else 0.0
    
    month_str = target_date.strftime('%Y-%m')

    # Assign threshold quantile dynamically: 98th for warm, 2nd for cold
    target_quantile = 0.02 if is_cold else 0.98
    monthly_thresh = ds_thresh.sel(lat=dc_lat, lon=dc_lon, quantile=target_quantile, method='nearest').sel(time=month_str).mean(dim='time')

    day_t = float(monthly_thresh.DayTime_Avg_enthalpy_thresholds.values)
    night_t = float(monthly_thresh.NightTime_Avg_enthalpy_thresholds.values)
    
    stats = {'day_val': day_t, 'night_val': night_t, 'day_hours': 0, 'day_cross': 0, 'night_hours': 0, 'night_cross': 0}
    
    # 1. Calculate 14-Day Event Crossings & Sustained Hours
    if len(enth_history) > 0:
        enth_diff = np.diff(enth_history)
        
        if is_cold:
            stats['max_hourly_jump'] = float(np.min(enth_diff)) if len(enth_diff) > 0 else 0.0
        else:
            stats['max_hourly_jump'] = float(np.max(enth_diff)) if len(enth_diff) > 0 else 0.0
            
        for thresh, prefix in [(day_t, 'day'), (night_t, 'night')]:
            if is_cold:
                event_active = (enth_history < thresh).astype(int)
            else:
                event_active = (enth_history > thresh).astype(int)
                
            stats[f'{prefix}_hours'] = int(np.sum(event_active))
            
            crossings = np.sum(np.diff(event_active) == 1)
            if event_active[0] == 1: crossings += 1 
            stats[f'{prefix}_cross'] = int(crossings)

    # 2. Number of Hours Above/Below Average in the 24h and 48h windows
    start_24 = target_date - pd.Timedelta(hours=24)
    end_24 = target_date - pd.Timedelta(hours=1)
    enth_24 = hourly_data.sel(time=slice(start_24, end_24)).enthalpy.values
    
    start_48 = target_date - pd.Timedelta(hours=48)
    end_48 = target_date - pd.Timedelta(hours=25)
    enth_48 = hourly_data.sel(time=slice(start_48, end_48)).enthalpy.values
    
    if is_cold:
        stats['hrs_avg_24'] = int(np.sum(enth_24 < avg_prior)) if len(enth_24) > 0 else 0
        stats['hrs_avg_48'] = int(np.sum(enth_48 < avg_prior)) if len(enth_48) > 0 else 0
    else:
        stats['hrs_avg_24'] = int(np.sum(enth_24 > avg_prior)) if len(enth_24) > 0 else 0
        stats['hrs_avg_48'] = int(np.sum(enth_48 > avg_prior)) if len(enth_48) > 0 else 0
        
    # 3. Day Of Surge (dH): Max/Min vs Baseline Average
    day_of_end = target_date + pd.Timedelta(hours=23)
    enth_day_of = hourly_data.sel(time=slice(target_date, day_of_end)).enthalpy.values
    
    if len(enth_day_of) > 0:
        if is_cold:
            stats['surge_day_of'] = float(np.min(enth_day_of) - avg_prior)
        else:
            stats['surge_day_of'] = float(np.max(enth_day_of) - avg_prior)
    else:
        stats['surge_day_of'] = 0.0
            
    ds_hourly.close(); ds_thresh.close()
    return stats

# ==========================================
# 2. PLOTTING FUNCTIONS (INDIVIDUAL & SUMMARY)
# ==========================================
def plot_datacenter_heat_map_tx(ax, target_date, df, ds_path, dc_id=None, is_summary=False, dc_list=None, is_cold=False):
    target_dc = df[df['id'] == dc_id] if not is_summary else df[df['id'] == dc_list[0]]
    if target_dc.empty: return
        
    state_abb = target_dc['state_abb'].values[0]
    state_dcs = df[df['state_abb'] == state_abb]
    aws_operators = ['Amazon Web Services', 'AWS', 'Amazon']
    aws_dcs = state_dcs[state_dcs['operator'].isin(aws_operators)]
    non_aws_dcs = state_dcs[~state_dcs['operator'].isin(aws_operators)]

    # FIX: Drop duplicates when loading the daily path dataset
    ds = xr.open_dataset(ds_path).drop_duplicates(dim='time')
    try: day_temp = ds.sel(time=target_date)['DayTime_Avg_Tair']
    except KeyError: ds.close(); return

    event_type = "Cold" if is_cold else "Heat"
    title = f"{event_type} Analysis ({target_date})" if not is_summary else f"Regional {event_type} Map - ALL DCs ({target_date})"
    ax.set_title(title, fontsize=12, fontweight='bold')

    cmap_choice = 'Blues_r' if is_cold else 'YlOrRd'
    temp_plot = ax.pcolormesh(ds.lon, ds.lat, day_temp, cmap=cmap_choice, shading='auto', alpha=0.85)
    
    cbar = plt.colorbar(temp_plot, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label('Avg Daytime Temp (°C)', fontsize=10)

    ax.scatter(non_aws_dcs['lon'], non_aws_dcs['lat'], c='grey', s=20, alpha=0.7, edgecolor='whitesmoke', linewidth=0.5, zorder=3)
    ax.scatter(aws_dcs['lon'], aws_dcs['lat'], c='black', s=40, marker='^', edgecolor='white', linewidth=0.8, zorder=4)

    if not is_summary and dc_id:
        t_lat, t_lon = target_dc['lat'].values[0], target_dc['lon'].values[0]
        ax.add_patch(patches.Rectangle((t_lon - 0.04, t_lat - 0.04), 0.08, 0.08, linewidth=2.5, edgecolor='purple', facecolor='none', zorder=6))

    def format_lon(x, pos): return f"{abs(x):g}°W" if x < 0 else f"{x:g}°E"
    def format_lat(x, pos): return f"{x:g}°N" if x > 0 else f"{abs(x):g}°S"
    ax.xaxis.set_major_formatter(FuncFormatter(format_lon))
    ax.yaxis.set_major_formatter(FuncFormatter(format_lat))
    ax.tick_params(axis='both', labelsize=8)
    ax.set_xlim(ds.lon.min().values, ds.lon.max().values)
    ax.set_ylim(ds.lat.min().values, ds.lat.max().values)
    ax.grid(True, linestyle=':', color='black', alpha=0.3, zorder=1)
    ds.close()

def plot_failure_event_with_baselines(axes, ds_path, thresh_path, target_date_str, df, dc_id=None, is_summary=False, dc_list=None, is_cold=False):
    ax1, ax2, ax3 = axes
    target_date = pd.to_datetime(target_date_str)
    start_date = target_date - pd.Timedelta(days=14)
    end_date = target_date + pd.Timedelta(days=3)
    month_str = target_date.strftime('%Y-%m')

    # FIX: Drop duplicates when loading the daily path and thresholds
    ds = xr.open_dataset(ds_path).drop_duplicates(dim='time')
    ds_thresh = xr.open_dataset(thresh_path).drop_duplicates(dim='time')
    
    target_quantile = 0.02 if is_cold else 0.98

    if is_summary:
        dc_infos = df[df['id'].isin(dc_list)]
        lats, lons = xr.DataArray(dc_infos['lat'].values, dims='points'), xr.DataArray(dc_infos['lon'].values, dims='points')
        event_data = ds.sel(lat=lats, lon=lons, method='nearest').sel(time=slice(start_date, end_date))
        event_data = event_data.interpolate_na(dim='time', method='linear').ffill(dim='time').bfill(dim='time')
        m_data = event_data.mean(dim='points')
        s_data = event_data.std(dim='points')
        times = m_data.time.values
    else:
        dc_lat, dc_lon = df[df['id'] == dc_id]['lat'].values[0], df[df['id'] == dc_id]['lon'].values[0]
        event_data = ds.sel(lat=dc_lat, lon=dc_lon, method='nearest').sel(time=slice(start_date, end_date))
        event_data = event_data.interpolate_na(dim='time', method='linear').ffill(dim='time').bfill(dim='time')
        m_data = event_data 
        times = event_data.time.values
        monthly_thresh = ds_thresh.sel(lat=dc_lat, lon=dc_lon, quantile=target_quantile, method='nearest').sel(time=month_str).mean(dim='time')

    day_times = times + pd.Timedelta(hours=12)

    # 1. Temp
    ax1.plot(day_times, m_data.DayTime_Avg_Tair, label='Day Avg', color='darkorange', linewidth=2)
    ax1.plot(times, m_data.NightTime_Avg_Tair, label='Night Avg', color='purple', linewidth=2)
    
    if is_summary:
        ax1.fill_between(day_times, m_data.DayTime_Avg_Tair - s_data.DayTime_Avg_Tair, m_data.DayTime_Avg_Tair + s_data.DayTime_Avg_Tair, color='darkorange', alpha=0.5)
        ax1.fill_between(times, m_data.NightTime_Avg_Tair - s_data.NightTime_Avg_Tair, m_data.NightTime_Avg_Tair + s_data.NightTime_Avg_Tair, color='purple', alpha=0.5)
    else:
        ax1.plot(day_times, event_data.DayTime_Tair_max, label='Day Max', color='firebrick', linestyle='--', alpha=0.5)
        ax1.plot(times, event_data.NightTime_Tair_max, label='Night Max', color='indigo', linestyle='--', alpha=0.5)
    
    ax1.set_ylabel('Temp (°C)', fontsize=9)
    ax1.set_title('Daily Build-up (14 Days Prior)' if not is_summary else 'Statewide Daily Build-up (Mean ± 1 SD)', fontsize=12, fontweight='bold')
    ax1.legend(loc='upper left', ncol=2 if not is_summary else 1, fontsize=7)
    
    ax_min, ax_max = (-15, 25) if is_cold else (10, 50)
    ax1.set_ylim(ax_min, ax_max); ax1.grid(True, alpha=0.3)

    # 2. Enthalpy
    ax2.plot(day_times, m_data.DayTime_Avg_enthalpy, color='darkorange', linewidth=2, label='Day Enthalpy')
    ax2.plot(times, m_data.NightTime_Avg_enthalpy, color='purple', linewidth=2, label='Night Enthalpy')
    
    if is_summary:
        ax2.fill_between(day_times, m_data.DayTime_Avg_enthalpy - s_data.DayTime_Avg_enthalpy, m_data.DayTime_Avg_enthalpy + s_data.DayTime_Avg_enthalpy, color='darkorange', alpha=0.5)
        ax2.fill_between(times, m_data.NightTime_Avg_enthalpy - s_data.NightTime_Avg_enthalpy, m_data.NightTime_Avg_enthalpy + s_data.NightTime_Avg_enthalpy, color='purple', alpha=0.5)
        
        monthly_t_all = ds_thresh.sel(lat=lats, lon=lons, method='nearest').sel(time=month_str).mean(dim='time')
        
        try:
            q_d = monthly_t_all.sel(quantile=target_quantile)
            d_m, d_s = q_d.DayTime_Avg_enthalpy_thresholds.mean(dim='points').values, q_d.DayTime_Avg_enthalpy_thresholds.std(dim='points').values
            n_m, n_s = q_d.NightTime_Avg_enthalpy_thresholds.mean(dim='points').values, q_d.NightTime_Avg_enthalpy_thresholds.std(dim='points').values
            
            ax2.axhline(d_m, color='red' if not is_cold else 'deepskyblue', linestyle='-.', alpha=0.7, label=f'{int(target_quantile*100)}th Pct (Day)')
            ax2.axhspan(d_m - d_s, d_m + d_s, color='red' if not is_cold else 'deepskyblue', alpha=0.15)
            ax2.axhline(n_m, color='indigo' if not is_cold else 'blue', linestyle='-.', alpha=0.7, label=f'{int(target_quantile*100)}th Pct (Night)')
            ax2.axhspan(n_m - n_s, n_m + n_s, color='indigo' if not is_cold else 'blue', alpha=0.15)
        except: pass
            
    else:
        ax2.axhline(monthly_thresh.DayTime_Avg_enthalpy_thresholds.values, color='firebrick' if not is_cold else 'deepskyblue', linestyle='-.', linewidth=1.5, label=f'{int(target_quantile*100)}th Pct (Day)')
        ax2.axhline(monthly_thresh.NightTime_Avg_enthalpy_thresholds.values, color='indigo' if not is_cold else 'blue', linestyle='-.', linewidth=1.5, label=f'{int(target_quantile*100)}th Pct (Night)')
        
    for ac in ASHRAE_CLASSES:
        h_max = get_max_enthalpy(ac['t'][1], ac['dp'][1])
        ax2.axhline(h_max, color=ac['color'], linestyle=':', linewidth=1.5, label=f"ASHRAE {ac['name']} Max")
        
    ax2.set_ylabel('Enthalpy (kJ/kg)', fontsize=9)
    ax2.legend(loc='upper left', ncol=4, fontsize=6)
    
    ax_min_e, ax_max_e = (-10, 50) if is_cold else (20, 95)
    ax2.set_ylim(ax_min_e, ax_max_e)
    ax2.grid(True, alpha=0.3)

    # 3. Humidity 
    ax3.plot(day_times, m_data.DayTime_Avg_Qair, color='darkorange', linewidth=2)
    ax3.plot(times, m_data.NightTime_Avg_Qair, color='purple', linewidth=2)
    
    if is_summary:
        ax3.fill_between(day_times, m_data.DayTime_Avg_Qair - s_data.DayTime_Avg_Qair, m_data.DayTime_Avg_Qair + s_data.DayTime_Avg_Qair, color='darkorange', alpha=0.5)
        ax3.fill_between(times, m_data.NightTime_Avg_Qair - s_data.NightTime_Avg_Qair, m_data.NightTime_Avg_Qair + s_data.NightTime_Avg_Qair, color='purple', alpha=0.5)
        
    ax3.set_ylabel('Specific Humidity (kg/kg)', fontsize=9)
    ax3.set_ylim(0.0, 0.02); ax3.grid(True, alpha=0.3)

    for ax in axes: 
        ax.axvspan(target_date, target_date + pd.Timedelta(days=1), color='red' if not is_cold else 'cyan', alpha=0.15)
        
    ax3.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
    ds.close(); ds_thresh.close()

def plot_hourly_failure_event(axes, hourly_path, thresh_path, target_date_str, df, dc_id=None, is_summary=False, dc_list=None, is_cold=False):
    ax1, ax2, ax3 = axes
    target_date = pd.to_datetime(target_date_str)
    start_date = target_date - pd.Timedelta(days=14)
    end_date = target_date + pd.Timedelta(days=3)
    month_str = target_date.strftime('%Y-%m')
    
    target_quantile = 0.02 if is_cold else 0.98

    # FIX: Drop duplicates when loading hourly and thresh datasets
    ds_hourly = xr.open_dataset(hourly_path).drop_duplicates(dim='time')
    ds_thresh = xr.open_dataset(thresh_path).drop_duplicates(dim='time')

    if is_summary:
        dc_infos = df[df['id'].isin(dc_list)]
        lats, lons = xr.DataArray(dc_infos['lat'].values, dims='points'), xr.DataArray(dc_infos['lon'].values, dims='points')
        event_data = ds_hourly.sel(lat=lats, lon=lons, method='nearest').sel(time=slice(start_date, end_date)).load()
        event_data = event_data.interpolate_na(dim='time', method='linear').ffill(dim='time').bfill(dim='time')
        m_data, s_data = event_data.mean(dim='points'), event_data.std(dim='points')
        times = m_data.time.values
    else:
        dc_lat, dc_lon = df[df['id'] == dc_id]['lat'].values[0], df[df['id'] == dc_id]['lon'].values[0]
        event_data = ds_hourly.sel(lat=dc_lat, lon=dc_lon, method='nearest').sel(time=slice(start_date, end_date)).load()
        event_data = event_data.interpolate_na(dim='time', method='linear').ffill(dim='time').bfill(dim='time')
        m_data = event_data
        times = event_data.time.values
        monthly_thresh = ds_thresh.sel(lat=dc_lat, lon=dc_lon, quantile=target_quantile, method='nearest').sel(time=month_str).mean(dim='time')

    lc = 'teal' if not is_cold else 'royalblue'
    
    # 1. Hourly Temp
    ax1.plot(times, m_data.Tair_C, color=lc, linewidth=1.5)
    if is_summary: ax1.fill_between(times, m_data.Tair_C - s_data.Tair_C, m_data.Tair_C + s_data.Tair_C, color=lc, alpha=0.5)
    ax1.set_ylabel('Temp (°C)', fontsize=9)
    ax1.set_title('Hourly Fluctuations (14 Days Prior)' if not is_summary else 'Statewide Hourly Build-up (Mean ± 1 SD)', fontsize=12, fontweight='bold')
    
    ax_min, ax_max = (-15, 25) if is_cold else (10, 50)
    ax1.set_ylim(ax_min, ax_max); ax1.grid(True, alpha=0.3)

    # 2. Hourly Enthalpy
    ax2.plot(times, m_data.enthalpy, color=lc, linewidth=1.5)
    if is_summary:
        ax2.fill_between(times, m_data.enthalpy - s_data.enthalpy, m_data.enthalpy + s_data.enthalpy, color=lc, alpha=0.5)
        monthly_t_all = ds_thresh.sel(lat=lats, lon=lons, method='nearest').sel(time=month_str).mean(dim='time')
        try:
            q_d = monthly_t_all.sel(quantile=target_quantile)
            d_m, d_s = q_d.DayTime_Avg_enthalpy_thresholds.mean(dim='points').values, q_d.DayTime_Avg_enthalpy_thresholds.std(dim='points').values
            n_m, n_s = q_d.NightTime_Avg_enthalpy_thresholds.mean(dim='points').values, q_d.NightTime_Avg_enthalpy_thresholds.std(dim='points').values
            
            ax2.axhspan(d_m - d_s, d_m + d_s, color='red' if not is_cold else 'deepskyblue', alpha=0.15)
            ax2.axhline(d_m, color='red' if not is_cold else 'deepskyblue', linestyle='-.', alpha=0.7)
            ax2.axhspan(n_m - n_s, n_m + n_s, color='indigo' if not is_cold else 'blue', alpha=0.15)
            ax2.axhline(n_m, color='indigo' if not is_cold else 'blue', linestyle='-.', alpha=0.7)
        except: pass
        
        for ac in ASHRAE_CLASSES:
            h_max = get_max_enthalpy(ac['t'][1], ac['dp'][1])
            ax2.axhline(h_max, color=ac['color'], linestyle=':', linewidth=1.5)
    else:
        ax2.axhline(monthly_thresh.DayTime_Avg_enthalpy_thresholds.values, color='firebrick' if not is_cold else 'deepskyblue', linestyle='-.', linewidth=1.5)
        ax2.axhline(monthly_thresh.NightTime_Avg_enthalpy_thresholds.values, color='midnightblue' if not is_cold else 'blue', linestyle='-.', linewidth=1.5)
        
    ax2.set_ylabel('Enthalpy', fontsize=9)
    ax_min_e, ax_max_e = (-10, 50) if is_cold else (20, 95)
    ax2.set_ylim(ax_min_e, ax_max_e); ax2.grid(True, alpha=0.3)

    # 3. Hourly Humidity 
    ax3.plot(times, m_data.Qair, color=lc, linewidth=1.5)
    if is_summary: ax3.fill_between(times, m_data.Qair - s_data.Qair, m_data.Qair + s_data.Qair, color=lc, alpha=0.5)
    ax3.set_ylabel('Specific Humidity (kg/kg)', fontsize=9); ax3.set_ylim(0.0, 0.02); ax3.grid(True, alpha=0.3)

    for ax in axes: ax.axvspan(target_date, target_date + pd.Timedelta(days=1), color='red' if not is_cold else 'cyan', alpha=0.15)
    ax3.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
    ds_hourly.close(); ds_thresh.close()
            

def plot_rh_seasonal_envelope(axes, nc_path, target_date_str, df, dc_id=None, is_summary=False, dc_list=None):
    ax1, ax2 = axes
    bg_data = get_precomputed_ashrae_background(nc_path, target_date_str)
    
    with xr.open_dataset(nc_path) as ds:
        ds = ds.drop_duplicates(dim='time') # FIX: Drop duplicates
        if is_summary:
            dc_infos = df[df['id'].isin(dc_list)]
            lats, lons = xr.DataArray(dc_infos['lat'].values, dims='points'), xr.DataArray(dc_infos['lon'].values, dims='points')
            tgt_ds = ds.sel(lat=lats, lon=lons, method='nearest').sel(time=target_date_str)
            
            tgt_day_t = tgt_ds['DayTime_Avg_Tair'].values
            tgt_day_rh = calc_rh(tgt_day_t, tgt_ds['DayTime_Avg_Qair'].values, tgt_ds['DayTime_Avg_PSurf'].values)
            dt_m, dt_s, dr_m, dr_s = np.nanmean(tgt_day_t), np.nanstd(tgt_day_t), np.nanmean(tgt_day_rh), np.nanstd(tgt_day_rh)

            tgt_nt_t = tgt_ds['NightTime_Avg_Tair'].values
            tgt_nt_rh = calc_rh(tgt_nt_t, tgt_ds['NightTime_Avg_Qair'].values, tgt_ds['NightTime_Avg_PSurf'].values)
            nt_m, nt_s, nr_m, nr_s = np.nanmean(tgt_nt_t), np.nanstd(tgt_nt_t), np.nanmean(tgt_nt_rh), np.nanstd(tgt_nt_rh)
            found_target = True
        else:
            dc_info = df[df['id'] == dc_id]
            if dc_info.empty: return
            try:
                tgt_ds = ds.sel(lat=dc_info['lat'].values[0], lon=dc_info['lon'].values[0], method='nearest').sel(time=target_date_str)
                found_target, tgt_day_t = True, tgt_ds['DayTime_Avg_Tair'].item()
                tgt_day_rh = calc_rh(tgt_day_t, tgt_ds['DayTime_Avg_Qair'].item(), tgt_ds['DayTime_Avg_PSurf'].item())
                tgt_night_t = tgt_ds['NightTime_Avg_Tair'].item()
                tgt_night_rh = calc_rh(tgt_night_t, tgt_ds['NightTime_Avg_Qair'].item(), tgt_ds['NightTime_Avg_PSurf'].item())
            except: found_target = False

    def format_panel(ax, H, xedges, yedges, title):
        H_masked = np.ma.masked_where(H < 1, H)
        ax.pcolormesh(xedges, yedges, H_masked.T, cmap='inferno', alpha=0.9, zorder=1, rasterized=True)
        for ac in ASHRAE_CLASSES:
            t_grid, b_bnd, t_bnd = get_ashrae_bounds(*ac['t'], *ac['rh'], *ac['dp'])
            ax.fill_between(t_grid, b_bnd, t_bnd, color=ac['color'], alpha=ac['alpha'], zorder=2)
            ax.plot(t_grid, t_bnd, color=ac['color'], linewidth=1, zorder=3)
            ax.plot(t_grid, b_bnd, color=ac['color'], linewidth=1, zorder=3)
            ax.plot([t_grid[0], t_grid[0]], [b_bnd[0], t_bnd[0]], color=ac['color'], linewidth=1.5, zorder=3)
            ax.plot([t_grid[-1], t_grid[-1]], [b_bnd[-1], t_bnd[-1]], color=ac['color'], linewidth=1.5, zorder=3)
        ax.set_title(title, fontsize=12, fontweight='bold')
        ax.set_xlim(-15, 50); ax.set_ylim(0, 100); ax.grid(alpha=0.3, linestyle='--')
        for i, t in enumerate([25, 30, 35, 40]): ax.text(t, 15, f'A{i+1}', color='darkgreen', fontsize=5, fontweight='bold')

    format_panel(ax1, bg_data['day_H'], bg_data['xedges'], bg_data['yedges'], "ASHRAE (Daytime)")
    ax1.set_xlabel('Temp (°C)', fontsize=9); ax1.set_ylabel('Relative Humidity (%)', fontsize=9)
    if found_target: 
        if is_summary: ax1.errorbar(dt_m, dr_m, xerr=dt_s, yerr=dr_s, fmt='*', color='#9f00ff', markersize=15, capsize=3, zorder=5, markeredgecolor='white', markeredgewidth=1)
        else: ax1.scatter(tgt_day_t, tgt_day_rh, color='#9f00ff', s=150, marker='*', zorder=5, edgecolors='white', linewidths=1)

    format_panel(ax2, bg_data['night_H'], bg_data['xedges'], bg_data['yedges'], "ASHRAE (Nighttime)")
    ax2.set_xlabel('Temp (°C)', fontsize=9)
    if found_target: 
        if is_summary: ax2.errorbar(nt_m, nr_m, xerr=nt_s, yerr=nr_s, fmt='*', color='#9f00ff', markersize=15, capsize=3, zorder=5, markeredgecolor='white', markeredgewidth=1)
        else: ax2.scatter(tgt_night_t, tgt_night_rh, color='#9f00ff', s=150, marker='*', zorder=5, edgecolors='white', linewidths=1)


# ==========================================
# 3. PDF GENERATION LOGIC 
# ==========================================
def draw_table(ax_table, stats_input, title, is_summary=False, is_cold=False):
    if is_summary:
        def get_ms(key, prefix=""):
            vals = [s[key] for s in stats_input if np.isfinite(s[key])]
            return f"{prefix}{np.nanmean(vals):.1f} ± {np.nanstd(vals):.1f}" if vals else "N/A"

        d_val = get_ms('day_val')
        n_val = get_ms('night_val')
        d_cross = get_ms('day_cross')
        d_hours = get_ms('day_hours')
        
        n_cross = get_ms('night_cross')
        n_hours = get_ms('night_hours')
        
        h48 = get_ms('hrs_avg_48')
        h24 = get_ms('hrs_avg_24')
        
        s_of_vals = [s['surge_day_of'] for s in stats_input if np.isfinite(s['surge_day_of'])]
        if s_of_vals:
            s_of = f"{np.nanmean(s_of_vals):+.1f} ± {np.nanstd(s_of_vals):.1f}"
        else:
            s_of = "N/A"
        
    else:
        stats = stats_input
        d_val = f"{stats['day_val']:.1f}" if np.isfinite(stats['day_val']) else "N/A"
        n_val = f"{stats['night_val']:.1f}" if np.isfinite(stats['night_val']) else "N/A"
        
        d_cross = f"{stats['day_cross']:.0f}"
        d_hours = f"{stats['day_hours']:.0f}"
        
        n_cross = f"{stats['night_cross']:.0f}"
        n_hours = f"{stats['night_hours']:.0f}"
        
        h48 = f"{stats['hrs_avg_48']:.0f}"
        h24 = f"{stats['hrs_avg_24']:.0f}"
        s_of = f"{stats['surge_day_of']:+.1f}"

    table_data = [
        ['Daytime', d_val, d_cross, d_hours, h48, h24, s_of],
        ['Nighttime', n_val, n_cross, n_hours, h48, h24, s_of]
    ]
    
    status_text = "Below" if is_cold else "Exceeded"
    avg_text = "Hrs < Avg" if is_cold else "Hrs > Avg"
    col_labels = [
        'Period', 'Threshold \n (kJ/kg)', 'Events \n (Crossings)', f'Total Hours \n {status_text}', 
        f'48-hr prior \n ({avg_text})', f'24-hr prior \n ({avg_text})', 'Surge \n (dH)'
    ]

    ax_table.set_title(title, fontsize=10, fontweight='bold', pad=5)
    table = ax_table.table(cellText=table_data, colLabels=col_labels, loc='center', cellLoc='center', bbox=[0, 0, 1, 1])
    
    table.auto_set_font_size(False); table.set_fontsize(7.5) 
    
    for (i, j), cell in table.get_celld().items():
        if i == 0: 
            cell.set_text_props(weight='bold', color='white')
            cell.set_facecolor('#4c4c4c')
            cell.set_height(0.45) 
        else: 
            cell.set_facecolor('#f2f2f2' if i % 2 == 0 else 'white')
            cell.set_height(0.275) 


def get_file_paths(state_abb):
    if state_abb == 'VA':
        return ('/discover/nobackup/cmbreen/datacenters/virginia_hourly/va_Daily_DayNight_Summary_CORRECTED.nc',
                '/discover/nobackup/cmbreen/datacenters/virginia_pure_hourly/va_Pure_Hourly_Summary_FIXED.nc',
                '/discover/nobackup/cmbreen/datacenters/virginia_hourly/va_daynight_threshold.nc')
    return ('/discover/nobackup/cmbreen/datacenters/texas_hourly/tx_Daily_DayNight_Summary_CORRECTED.nc',
            '/discover/nobackup/cmbreen/datacenters/texas_pure_hourly/tx_Pure_Hourly_Summary_FIXED.nc',
            '/discover/nobackup/cmbreen/datacenters/texas_hourly/tx_daynight_threshold.nc')

def generate_master_panel(pdf, target_date, df, state_abb, dc_id=None, is_summary=False, dc_list=None, all_stats=None, is_cold=False):
    daily_nc, hourly_nc, thresh_nc = get_file_paths(state_abb)
    fig = plt.figure(figsize=(16, 9), dpi=150)
    gs = GridSpec(2, 2, figure=fig, width_ratios=[1, 1.2], height_ratios=[1, 1], wspace=0.15, hspace=0.25)
    
    if is_summary:
        fig.suptitle(f"STATEWIDE SUMMARY DASHBOARD | State: {state_abb} | Target Date: {target_date}", fontsize=18, fontweight='bold', y=0.96)
    else:
        operator = df[df['id'] == dc_id]['operator'].values[0]
        if pd.isna(operator): operator = df[df['id'] == dc_id]['name'].values[0]
        fig.suptitle(f"Failure Analysis | ID: {dc_id} ({operator}) | Target Date: {target_date}", fontsize=18, fontweight='bold', y=0.96)

    # 1. Top Left (Map & Table)
    gs_left = gs[0, 0].subgridspec(2, 2, height_ratios=[2.5, 1], width_ratios=[0.85, 0.15], hspace=0.4)
    ax_map = fig.add_subplot(gs_left[0, 0]); ax_table = fig.add_subplot(gs_left[1, :]); ax_table.axis('off')
    
    plot_datacenter_heat_map_tx(ax_map, target_date, df, daily_nc, dc_id=dc_id, is_summary=is_summary, dc_list=dc_list, is_cold=is_cold)

    if is_summary:
        surge_vals = [s['max_hourly_jump'] for s in all_stats if 'max_hourly_jump' in s]
        max_surge_m = np.nanmean(surge_vals) if surge_vals else 0.0
        max_surge_s = np.nanstd(surge_vals) if surge_vals else 0.0
        
        title_str = f"Statewide Average - 14-Day Pre-Event Summary (Avg Max Hourly Change: {max_surge_m:+.1f} ± {max_surge_s:.1f} kJ/kg)"
        draw_table(ax_table, all_stats, title_str, is_summary=True, is_cold=is_cold)
    else:
        dc_lat, dc_lon = df[df['id'] == dc_id]['lat'].values[0], df[df['id'] == dc_id]['lon'].values[0]
        stats = compute_threshold_stats(daily_nc, hourly_nc, thresh_nc, target_date, dc_lat, dc_lon, is_cold=is_cold)
        max_surge = stats.get('max_hourly_jump', 0.0)
        
        draw_table(ax_table, stats, f"14-Day Pre-Event Summary (Max Hourly Change: {max_surge:+.1f} kJ/kg)", is_summary=False, is_cold=is_cold)

    # 2. Top Right (Daily)
    gs_daily = gs[0, 1].subgridspec(3, 1, hspace=0.1)
    ax_d1, ax_d2, ax_d3 = fig.add_subplot(gs_daily[0, 0]), fig.add_subplot(gs_daily[1, 0]), fig.add_subplot(gs_daily[2, 0])
    plt.setp(ax_d1.get_xticklabels(), visible=False); plt.setp(ax_d2.get_xticklabels(), visible=False)
    plot_failure_event_with_baselines([ax_d1, ax_d2, ax_d3], daily_nc, thresh_nc, target_date, df, dc_id, is_summary, dc_list, is_cold=is_cold)

    # 3. Bottom Left (ASHRAE)
    gs_ashrae = gs[1, 0].subgridspec(1, 2, wspace=0.1)
    ax_a1, ax_a2 = fig.add_subplot(gs_ashrae[0, 0]), fig.add_subplot(gs_ashrae[0, 1])
    plt.setp(ax_a2.get_yticklabels(), visible=False)
    plot_rh_seasonal_envelope([ax_a1, ax_a2], daily_nc, target_date, df, dc_id, is_summary, dc_list)

    # 4. Bottom Right (Hourly)
    gs_hourly = gs[1, 1].subgridspec(3, 1, hspace=0.1)
    ax_h1, ax_h2, ax_h3 = fig.add_subplot(gs_hourly[0, 0]), fig.add_subplot(gs_hourly[1, 0]), fig.add_subplot(gs_hourly[2, 0])
    plt.setp(ax_h1.get_xticklabels(), visible=False); plt.setp(ax_h2.get_xticklabels(), visible=False)
    plot_hourly_failure_event([ax_h1, ax_h2, ax_h3], hourly_nc, thresh_nc, target_date, df, dc_id, is_summary, dc_list, is_cold=is_cold)

    pdf.savefig(fig, bbox_inches='tight')
    plt.close(fig)
    return stats if not is_summary else None

# ==========================================
# 4. MAIN EXECUTION 
# ==========================================
if __name__ == "__main__":
    df = pd.read_csv('~/INNOVATE/im3_open_source_data_center_atlas_v2026.02.09.csv')
    
    tx_daily_nc = '/discover/nobackup/cmbreen/datacenters/texas_hourly/tx_Daily_DayNight_Summary_CORRECTED.nc'
    with xr.open_dataset(tx_daily_nc) as ds_tx:
        ds_tx = ds_tx.drop_duplicates(dim='time') # FIX: Drop duplicates here too for consistency
        tx_min_lat, tx_max_lat = ds_tx.lat.min().item(), ds_tx.lat.max().item()
        tx_min_lon, tx_max_lon = ds_tx.lon.min().item(), ds_tx.lon.max().item()
    
    tx_df = df[(df['state_abb'] == 'TX') & (df['lat'] >= tx_min_lat) & (df['lat'] <= tx_max_lat) & (df['lon'] >= tx_min_lon) & (df['lon'] <= tx_max_lon)]
    
    # -------------------------------------------------------------
    # CREATE SPECIFIC DATACENTER LISTS
    # -------------------------------------------------------------
    # 1. Warm Event Default Lists (All TX, AWS VA)
    tx_ids = tx_df['id'].tolist()
    aws_ops = ['Amazon Web Services', 'AWS', 'Amazon']
    va_ids = df[(df['state_abb'] == 'VA') & (df['operator'].isin(aws_ops))]['id'].tolist()

    # 2. Cold Event Meta Lists (Meta TX, Meta VA)
    tx_meta_mask = tx_df['operator'].str.contains('meta|facebook', case=False, na=False) | \
                   tx_df['name'].str.contains('meta|facebook', case=False, na=False)
    tx_meta_ids = tx_df[tx_meta_mask]['id'].tolist()
    
    va_meta_mask = (df['state_abb'] == 'VA') & \
                   (df['operator'].str.contains('meta|facebook', case=False, na=False) | \
                    df['name'].str.contains('meta|facebook', case=False, na=False))
    va_meta_ids = df[va_meta_mask]['id'].tolist()

    target_events = [
        {"date": "2012-06-29", "state": "VA", "desc": "AWS_us-east-1"},
        {"date": "2023-07-31", "state": "TX", "desc": "First_Major_Peak"},
        {"date": "2023-08-10", "state": "TX", "desc": "Summer_2023_Peak"},
        {"date": "2023-08-17", "state": "TX", "desc": "Late_Aug_Heatwave_1"},
        {"date": "2023-08-24", "state": "TX", "desc": "Late_Aug_Heatwave_2"},
        {"date": "2023-09-05", "state": "TX", "desc": "Sept_Heatwave"}, 
        {"date": "2025-02-11", "state": "TX", "desc": "Feb_Cold_Snap"}, 
        {"date": "2025-02-11", "state": "VA", "desc": "Feb_Cold_Snap"} 
    ]

    for event in target_events:
        event_date, event_state, event_desc = event["date"], event["state"], event["desc"]
        
        is_cold_event = 'Cold' in event_desc
        
        if is_cold_event:
            dc_list = va_meta_ids if event_state == 'VA' else tx_meta_ids
        else:
            dc_list = va_ids if event_state == 'VA' else tx_ids

        if not dc_list:
            print(f"\nWARNING: No datacenters found for {event_state} on {event_date}. Skipping.")
            continue

        output_dir = "/discover/nobackup/cmbreen/datacenters/output_pdfs/" 
        os.makedirs(output_dir, exist_ok=True) 

        output_pdf = f"{output_dir}Datacenter_Panels_{event_state}_{event_date}_{event_desc}.pdf"
        print(f"\n{'='*50}\nCreating {output_pdf} ({len(dc_list)} individual pages + 1 Summary)\n{'='*50}")
        
        event_stats_list = []
        with PdfPages(output_pdf) as pdf:
            # 1. Generate Individual Panels
            for i, dc_id in enumerate(dc_list):
                print(f"  [{i+1}/{len(dc_list)}] Processing DC {dc_id} on {event_date}...")
                try:
                    stats = generate_master_panel(pdf, event_date, df, event_state, dc_id=dc_id, is_summary=False, is_cold=is_cold_event)
                    if stats: event_stats_list.append(stats)
                except Exception as e:
                    print(f"  -> ERROR plotting DC {dc_id}: {e}")
                    
            # 2. Generate Final Statewide Summary Panel
            if event_stats_list:
                print(f"  [+] Generating Statewide Summary Panel...")
                generate_master_panel(pdf, event_date, df, event_state, is_summary=True, dc_list=dc_list, all_stats=event_stats_list, is_cold=is_cold_event)

        print(f"-> Successfully saved {output_pdf}")
