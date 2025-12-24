import json
import os
import re
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.cluster import AgglomerativeClustering

# ==========================================
# CONFIGURATION
# ==========================================
FILES = {
    2023: '2023.json',
    2024: '2024.json',
    2025: '2025.json'
}

# The Umbrella Organizations you want to inspect
TARGET_UMBRELLAS = [
    "NumFOCUS", 
    "Python Software Foundation"
]

# AI Threshold: How similar must titles be to be considered the same org?
# 0.0 = Everything is the same, 1.0 = Exact match only. 
# 0.4 is a good "Semantic" sweet spot for titles.
DISTANCE_THRESHOLD = 0.4 

# ==========================================
# HELPER FUNCTIONS
# ==========================================
def extract_suborg_candidate(title, description):
    """
    Heuristic to guess the sub-org name from the project title.
    Common formats: "ArviZ: Support for X" or "Update mlpack to..."
    """
    # 1. Try "Name: Title" format (Very common in PSF)
    match = re.search(r'^([\w\s\-\.]+(?:Library|Tool|Framework)?):\s', title)
    if match:
        return match.group(1).strip()
    
    # 2. Try to find the first proper noun in the title?
    # This is risky, so we fallback to returning the whole title 
    # and letting the AI cluster it.
    return title

def load_projects(files, target_umbrellas):
    all_projects = []
    
    for year, filename in files.items():
        if not os.path.exists(filename):
            print(f"⚠️ Warning: {filename} not found. Skipping {year}.")
            continue
            
        try:
            with open(filename, 'r', encoding='utf-16') as f:
                data = json.load(f)
                
            # Handle different JSON structures (list of orgs vs dict)
            orgs = data.get('organizations', []) if isinstance(data, dict) else data
            
            for org in orgs:
                # Check if this org is one of our Targets
                # We use partial matching (e.g. "NumFOCUS Foundation" matches "NumFOCUS")
                matched_umbrella = next((t for t in target_umbrellas if t.lower() in org.get('name', '').lower()), None)
                
                if matched_umbrella:
                    for proj in org.get('projects', []):
                        title = proj.get('title', '')
                        desc = proj.get('description', '')
                        candidate_name = extract_suborg_candidate(title, desc)
                        
                        all_projects.append({
                            'year': year,
                            'umbrella': matched_umbrella,
                            'original_title': title,
                            'candidate_name': candidate_name,
                            'full_text': candidate_name # We embed this
                        })
                        
        except Exception as e:
            print(f"❌ Error reading {filename}: {e}")
            
    return pd.DataFrame(all_projects)

# ==========================================
# MAIN EXECUTION
# ==========================================
print("📂 Loading data...")
df = load_projects(FILES, TARGET_UMBRELLAS)

if df.empty:
    print("❌ No projects found. Check your JSON files and lists.")
    exit()

print(f"✅ Loaded {len(df)} total projects under {TARGET_UMBRELLAS}.")

print("🧠 Loading AI Model (all-MiniLM-L6-v2)...")
model = SentenceTransformer('all-MiniLM-L6-v2')

# Process one Umbrella at a time to avoid mixing "NumFOCUS" projects with "PSF" projects
final_results = {}

for umbrella in TARGET_UMBRELLAS:
    print(f"\n🔍 Analyzing: {umbrella}...")
    
    # Filter data for this umbrella
    subset = df[df['umbrella'] == umbrella].copy()
    
    if subset.empty:
        print("   No projects found.")
        continue

    # 1. Create Embeddings
    print(f"   Embedding {len(subset)} projects...")
    embeddings = model.encode(subset['full_text'].tolist(), show_progress_bar=False)
    
    # 2. Normalize embeddings
    embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
    
    # 3. Cluster (Agglomerative Clustering is great for 'grouping' unknown counts)
    # We use cosine distance (1 - similarity)
    clustering = AgglomerativeClustering(
        n_clusters=None, 
        metric='cosine', 
        linkage='average',
        distance_threshold=DISTANCE_THRESHOLD
    )
    cluster_labels = clustering.fit_predict(embeddings)
    subset['cluster_id'] = cluster_labels
    
    # 4. Check Presence Across Years
    consistent_orgs = []
    
    for cluster_id in sorted(subset['cluster_id'].unique()):
        cluster_items = subset[subset['cluster_id'] == cluster_id]
        years_present = set(cluster_items['year'].unique())
        
        # KEY CHECK: Must be in 2023, 2024, AND 2025
        if {2023, 2024, 2025}.issubset(years_present):
            # Pick the most common name in the cluster to represent the Org
            representative_name = cluster_items['candidate_name'].mode()[0]
            
            # Save stats
            consistent_orgs.append({
                'name': representative_name,
                'count_2023': len(cluster_items[cluster_items['year'] == 2023]),
                'count_2024': len(cluster_items[cluster_items['year'] == 2024]),
                'count_2025': len(cluster_items[cluster_items['year'] == 2025]),
                'variations': cluster_items['candidate_name'].unique()[:3] # Show variations for debugging
            })
    
    final_results[umbrella] = consistent_orgs

# ==========================================
# OUTPUT
# ==========================================
print("\n" + "="*60)
print("🏆 CONSISTENT SUB-ORGANIZATIONS (2023 - 2025)")
print("="*60)

for umbrella, orgs in final_results.items():
    print(f"\n📁 Under: {umbrella}")
    if not orgs:
        print("   (No organizations found present in all 3 years)")
        continue
        
    # Sort by total activity
    orgs.sort(key=lambda x: x['count_2025'], reverse=True)
    
    print(f"   {'Name':<30} | '23 | '24 | '25 | Matches (Debug)")
    print("   " + "-"*65)
    
    for o in orgs:
        debug_matches = ", ".join(o['variations']).replace('\n', '')[:30]
        print(f"   {o['name']:<30} |  {o['count_2023']} |  {o['count_2024']} |  {o['count_2025']} | {debug_matches}...")