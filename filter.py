import json
import os
import re
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.cluster import AgglomerativeClustering

# --- CONFIGURATION ---
FILES = {
    2023: '2023.json',
    2024: '2024.json',
    2025: '2025.json'
}

TARGET_UMBRELLAS = [
    "NumFOCUS", 
    "Python Software Foundation"
]

# Strictness for "Same Organization" (0.0=Identical, 1.0=Different)
DISTANCE_THRESHOLD = 0.4 

# --- ROBUST FILE LOADER ---
def load_and_fix_json(filepath):
    """
    Brute-force attempts to read JSON with various encodings.
    """
    if not os.path.exists(filepath):
        print(f"⚠️ Warning: {filepath} not found.")
        return None

    # Order matters: specific -> generic -> fallback
    encodings_to_try = [
        'utf-8',
        'utf-8-sig',   # Handles UTF-8 with AND without BOM
        'utf-16',      # Standard UTF-16 with BOM
        'utf-16-le',   # Windows Unicode (often causes 'truncated' error if file is actually utf-8)
        'cp1252',      # Standard Windows ANSI
        'latin-1'      # The "nuclear option" - reads any byte stream
    ]
    
    parsed_json = None
    successful_encoding = None

    for enc in encodings_to_try:
        try:
            with open(filepath, 'r', encoding=enc) as f:
                raw = f.read()
                
            # Heuristic: If it reads but looks like garbage (e.g. lots of nulls), fail it manually
            # JSON shouldn't have null bytes usually
            if '\0' in raw: 
                continue

            # Strip chat metadata if present
            json_start = raw.find('{')
            if json_start != -1:
                raw = raw[json_start:]
            
            parsed_json = json.loads(raw)
            successful_encoding = enc
            break # Success! Stop trying other encodings.
            
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
            continue

    if parsed_json:
        print(f"✅ Read {filepath} using {successful_encoding}")
        return parsed_json
    else:
        print(f"❌ Failed to read {filepath} (Tried: {encodings_to_try})")
        return None

# --- DATA PROCESSING ---
def extract_suborg_candidate(title, description):
    # Try "Name: Title" format (Common in PSF)
    match = re.search(r'^([\w\s\-\.]+(?:Library|Tool|Framework)?):\s', title)
    if match:
        clean = match.group(1).strip()
        if len(clean) > 2 and clean.lower() not in ["project", "idea", "gsoc"]:
            return clean
    return title

def load_projects(files, target_umbrellas):
    all_projects = []
    
    for year, filename in files.items():
        data = load_and_fix_json(filename)
        if not data: continue
            
        orgs = data.get('organizations', []) if isinstance(data, dict) else data
        
        for org in orgs:
            org_name = org.get('name', '')
            matched_umbrella = next((t for t in target_umbrellas if t.lower() in org_name.lower()), None)
            
            if matched_umbrella:
                projects = org.get('projects', [])
                for proj in projects:
                    title = proj.get('title', '')
                    desc = proj.get('description', '')
                    candidate_name = extract_suborg_candidate(title, desc)
                    
                    all_projects.append({
                        'year': year,
                        'umbrella': matched_umbrella,
                        'original_title': title,
                        'candidate_name': candidate_name,
                        'full_text': candidate_name
                    })
            
    return pd.DataFrame(all_projects)

# --- MAIN EXECUTION ---
print("🚀 Starting analysis...")
df = load_projects(FILES, TARGET_UMBRELLAS)

if df.empty:
    print("❌ No projects loaded. Exiting.")
    exit()

print(f"✅ Total projects loaded: {len(df)}")
print("🧠 Loading AI Model...")
try:
    model = SentenceTransformer('all-MiniLM-L6-v2')
except Exception as e:
    print(f"AI Error: {e}")
    exit()

# Analyze and Filter
final_output = {}

for umbrella in TARGET_UMBRELLAS:
    subset = df[df['umbrella'] == umbrella].copy()
    if subset.empty: continue

    print(f"   Embedding {len(subset)} projects for {umbrella}...")
    embeddings = model.encode(subset['full_text'].tolist(), show_progress_bar=False)
    embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
    
    clustering = AgglomerativeClustering(
        n_clusters=None, 
        metric='cosine', 
        linkage='average',
        distance_threshold=DISTANCE_THRESHOLD
    )
    subset['cluster_id'] = clustering.fit_predict(embeddings)
    
    consistent_orgs = []
    for cid in sorted(subset['cluster_id'].unique()):
        cluster_items = subset[subset['cluster_id'] == cid]
        years_present = set(cluster_items['year'].unique())
        
        # THE GOLDEN RULE: Must be in 2023, 2024, AND 2025
        if {2023, 2024, 2025}.issubset(years_present):
            best_name = cluster_items['candidate_name'].mode()[0]
            # If the mode is generic like "Project", try finding a better one in the cluster
            if len(best_name) < 4: 
                 best_name = max(cluster_items['candidate_name'], key=len)

            consistent_orgs.append(best_name)
            
    final_output[umbrella] = consistent_orgs

print("\n" + "="*60)
print("🏆 ALWAYS PRESENT (2023, 2024, 2025)")
print("="*60)

for umbrella, orgs in final_output.items():
    print(f"\n📁 {umbrella}:")
    if not orgs:
        print("   (None found)")
    for o in sorted(list(set(orgs))):
        print(f"   - {o}")