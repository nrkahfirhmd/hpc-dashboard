import glob 
import os
import re
import pandas as pd

def parse_all_logs(base_path="logs"):
    data_list = []
    
    breakdown_keys = ['Pair', 'Neigh', 'Comm', 'Output', 'Modify', 'Other']

    files = glob.glob(os.path.join(base_path, "**", "log.*"), recursive=True)

    for filepath in files:
        filename = os.path.basename(filepath)
        parts = filename.split('.')
        if len(parts) < 3: continue

        env_type = parts[1].capitalize()
        try:
            cores = int(parts[2])
        except ValueError:
            continue

        with open(filepath, 'r') as f:
            content = f.read()

            perf_match = re.search(
                r'Performance:.*,\s+([0-9.]+)\s+timesteps/s', content)
            ts_per_sec = float(perf_match.group(1)) if perf_match else None

            loop_match = re.search(r'Loop time of\s+([0-9.]+)', content)
            loop_time = float(loop_match.group(1)) if loop_match else None

            comm_match = re.search(
                r'Comm\s+\|.*\|\s+([0-9.]+)\s*$', content, re.MULTILINE)
            comm_overhead = float(comm_match.group(1)) if comm_match else 0.0

            if ts_per_sec:
                entry = {
                    "Cores": cores,
                    "Environment": env_type,
                    "Timesteps/s": ts_per_sec,
                    "Loop Time (s)": loop_time,
                    "Comm (%)": comm_overhead
                }
                
                for key in breakdown_keys:
                    match = re.search(rf'{key}\s+\|.*\|\s+([0-9.]+)\s*$', content, re.MULTILINE)
                    entry[key] = float(match.group(1)) if match else 0.0
                
                data_list.append(entry)

    if not data_list:
        print("Tidak ada log ditemukan. Menggunakan default data")
        cores_list = [1, 2, 4, 8, 16, 32]

        for c in cores_list:
            data_list.append({
                "Cores": c,
                "Environment": "Baremetal",
                "Timesteps/s": 30 * c * 0.95,
                "Loop Time (s)": 1000/c,
                "Comm (%)": 2.5,
                "Pair": 70, "Neigh": 15, "Comm": 5, "Output": 5, "Modify": 3, "Other": 2
            })
            data_list.append({
                "Cores": c,
                "Environment": "Kubernetes",
                "Timesteps/s": 30 * c * 0.85,
                "Loop Time (s)": 1000/c * 0.85,
                "Comm (%)": 2.5 + (c * 0.5),
                "Pair": 70 - (c * 0.1), "Neigh": 15, "Comm": 70 - (c * 0.1), "Output": 5, "Modify": 3, "Other": 2
            })

    return pd.DataFrame(data_list).sort_values(by="Cores")

def parse_osu_log(base_path="logs_osu"):
    data_list = []
    
    files = glob.glob(os.path.join(base_path, "log.osu.*.*"))
    
    for filepath in files:
        filename = os.path.basename(filepath)
        parts = filename.split('.')
        
        if len(parts) < 4: continue
        
        env = parts[2].capitalize()
        try: 
            count = int(parts[3])
        except ValueError:
            continue
    
        with open(filepath, 'r') as f:
            for line in f:
                if line.startswith('#') or not line.strip():
                    continue
                
                cols = line.split()
                if len(cols) >= 2:
                    try:
                        size = int(cols[0])
                        latency = float(cols[1])
                        
                        bandwidth = (size / 1048576) / (latency / 1000000) if latency > 0 else 0
                        
                        data_list.append({
                            "Environment": env,
                            "Node Count": count,
                            "Message Size": size,
                            "Latency (us)": latency,
                            "Bandwidth (MB/s)": bandwidth
                        })
                    except ValueError: continue
    
    if not data_list:
        print("Menggunakan Data Dummy")
        sizes = [64, 256, 1024, 4096, 65536, 1048576]
        counts = [2, 4, 8, 16, 32]
        
        for c in counts:
            for s in sizes:
                lat_bm = (s/1000) + (c * 0.1)
                data_list.append({"Environment": "Baremetal", "Node Count": c, "Message Size": s, "Latency (us)": lat_bm, "Bandwidth (MB/s)": s/lat_bm})
                
                lat_k8s = lat_bm * 1.2
                data_list.append({"Environment": "K8s", "Node Count": c, "Message Size": s, "Latency (us)": lat_k8s, "Bandwidth (MB/s)": s/lat_k8s})

    return pd.DataFrame(data_list).sort_values(by="Node Count")

def calculate_summary(df):
    res = {}
    
    pivot_df = df.pivot(index='Cores', columns='Environment', values=['Timesteps/s', 'Loop Time (s)', 'Comm (%)'])
    
    if 'Baremetal' not in pivot_df.columns.levels[1] or 'Kubernetes' not in pivot_df.columns.levels[1]:
        return "N/A", "N/A", "N/A", "N/A"
    
    speed_delta = ((pivot_df['Timesteps/s']['Kubernetes'] - pivot_df['Timesteps/s']['Baremetal']) / pivot_df['Timesteps/s']['Baremetal']) * 100
    res['avg_speed_drop'] = speed_delta.mean()
    
    time_delta = ((pivot_df['Loop Time (s)']['Kubernetes'] - pivot_df['Loop Time (s)']['Baremetal']) / pivot_df['Loop Time (s)']['Baremetal']) * 100
    res['avg_time_increase'] = time_delta.mean()
    
    avg_comm_k8s = pivot_df['Comm (%)']['Kubernetes'].mean()
    avg_comm_bm = pivot_df['Comm (%)']['Baremetal'].mean()
    res['avg_comm_k8s'] = avg_comm_k8s
    
    res['comm_delta_percent'] = ((avg_comm_k8s - avg_comm_bm) / avg_comm_bm) * 100
    
    max_core = df['Cores'].max()
    try:
        speed_max_core_bm = pivot_df.loc[max_core, ('Timesteps/s', 'Baremetal')]
        speed_max_core_k8s = pivot_df.loc[max_core, ('Timesteps/s', 'Kubernetes')]
        res['speed_max_core_k8s'] = speed_max_core_k8s
        res['max_core_perf_gap'] = ((speed_max_core_k8s - speed_max_core_bm) / speed_max_core_bm) * 100
    except: 
        res['max_core_perf_gap'] = 0
        
    return res

def get_color(value, inverse=False):
    if inverse:
        return "danger" if value > 10 else "warning" if value > 0 else "success"
    else:
        return "danger" if value < -10 else "warning" if value < 0 else "success"