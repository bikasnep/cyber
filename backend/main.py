from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import feedparser
import requests
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from contextlib import asynccontextmanager
import time
import re

# Configuration
# Configuration
# Structure: Category -> [Sub-categories]
CATEGORIES = {
    "5G": ["Vendor CVEs", "5G Core", "O-RAN", "CISA Alerts", "Threat Intel", "Cloud Native"],
    "Identity": ["Entra"],
    "Network Security": ["Zscaler", "A10 Load Balancer"],
    "Nepal": ["Cyber Security Issues"],
    "AI Security Intel": [
        "General AI Security",
        "Telecom", # New dedicated page
        "Prompt Injection", 
        "Data Extraction", 
        "Adversarial Attacks", 
        "Supply Chain Poisoning", 
        "AI-Assisted Recon", 
        "AI Social Engineering", 
        "API & Platform Abuse", 
        "Agent Attacks", 
        "AI Malware", 
        "Credential Automation"
    ]
}

# Flattened keywords for searching
KEYWORDS = [item for sublist in CATEGORIES.values() for item in sublist] + ["5G", "Identity", "Network Security", "Nepal", "AI Security Intel", "Telecom"]

RSS_FEEDS = [
    # --- 5G Feeds (Last 7 Days) ---
    
    # 1. Vendor CVEs (Nokia, Ericsson, Huawei, Mavenir)
    "https://news.google.com/rss/search?q=(Nokia+OR+Ericsson+OR+Huawei+OR+Mavenir)+AND+(CVE+OR+vulnerability)+when:7d&hl=en-US&gl=US&ceid=US:en",
    
    # 2. 5G Core Bugs (AMF/SMF/UPF/NEF/PCF)
    "https://news.google.com/rss/search?q=(AMF+OR+SMF+OR+UPF+OR+NEF+OR+PCF)+AND+5G+AND+(vulnerability+OR+exploit)+when:7d&hl=en-US&gl=US&ceid=US:en",
    
    # 3. O-RAN Exploits
    "https://news.google.com/rss/search?q=O-RAN+AND+(exploit+OR+vulnerability+OR+security)+when:7d&hl=en-US&gl=US&ceid=US:en",
    
    # 4. CISA Alerts (Specific to 5G/Critical Infra)
    "https://news.google.com/rss/search?q=CISA+AND+(5G+OR+telecom+OR+critical+infrastructure)+when:7d&hl=en-US&gl=US&ceid=US:en",
    
    # 5. Nation-state Activity
    "https://news.google.com/rss/search?q=5G+AND+(nation-state+OR+APT+OR+cyber+espionage)+when:7d&hl=en-US&gl=US&ceid=US:en",
    
    # 6. Cloud-native & Kubernetes Supply Chain (CNFs)
    "https://news.google.com/rss/search?q=(Kubernetes+OR+k8s+OR+CNF+OR+container)+AND+5G+AND+(security+OR+supply+chain)+when:7d&hl=en-US&gl=US&ceid=US:en",

    # --- Other Categories ---
    "https://news.google.com/rss/search?q=Microsoft+Entra+vulnerability+when:7d&hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=Zscaler+vulnerability+when:7d&hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=A10+Networks+AND+(vulnerability+OR+CVE)+when:7d&hl=en-US&gl=US&ceid=US:en",
    
    # --- Nepal Feeds ---
    "https://news.google.com/rss/search?q=Nepal+AND+(cyber+security+OR+vulnerability+OR+hack+OR+breach)+when:7d&hl=en-US&gl=US&ceid=US:en",

    # --- AI Security Intel Feeds (Broad to catch all TTPs + Telecom specific) ---
    "https://news.google.com/rss/search?q=(AI+OR+LLM+OR+GPT)+AND+(exploit+OR+attack+OR+vulnerability+OR+security)+when:7d&hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=(prompt+injection+OR+jailbreak+OR+model+theft+OR+adversarial+example)+when:7d&hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=(deepfake+OR+voice+cloning+OR+AI+phishing+OR+WormGPT)+when:7d&hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=(telecom+OR+5G+OR+telco)+AND+(AI+OR+LLM)+AND+(attack+OR+security+OR+threat)+when:7d&hl=en-US&gl=US&ceid=US:en"
]

# In-memory storage
news_cache = []
github_cache = []

GITHUB_QUERIES = [
    "5G vulnerability", "5G core exploit", "O-RAN security",
    "Entra ID exploit", "Azure AD attack",
    "Zscaler bypass", "A10 Load Balancer CVE",
    "AI LLM jailbreak", "Prompt injection tool", "Model theft attack",
    "Telecom pentest", "GTP exploit", "SCTP fuzzing"
]

def categorize_item(text):
    """
    Helper to determine category and subcategory based on text.
    """
    text_lower = text.lower()
    item_category = "General"
    item_subcategory = "General"

    # 5G Categorization Logic
    if "5g" in text or any(x in text for x in ["Nokia", "Ericsson", "Huawei", "Mavenir", "O-RAN", "CISA", "Kubernetes", "AMF", "SMF"]):
        item_category = "5G"
        if any(v in text for v in ["Nokia", "Ericsson", "Huawei", "Mavenir"]):
            item_subcategory = "Vendor CVEs"
        elif any(c in text for c in ["AMF", "SMF", "UPF", "NEF", "PCF"]):
            item_subcategory = "5G Core"
        elif "O-RAN" in text:
            item_subcategory = "O-RAN"
        elif "CISA" in text:
            item_subcategory = "CISA Alerts"
        elif any(n in text_lower for n in ["nation-state", "apt", "espionage"]):
            item_subcategory = "Threat Intel"
        elif any(k in text_lower for k in ["kubernetes", "k8s", "cnf", "container"]):
            item_subcategory = "Cloud Native"
        else:
            item_subcategory = "General 5G"

    # Other Categories
    elif "Entra" in text:
        item_category = "Identity"
        item_subcategory = "Entra"
    elif "Zscaler" in text:
        item_category = "Network Security"
        item_subcategory = "Zscaler"
    elif "A10" in text:
        item_category = "Network Security"
        item_subcategory = "A10 Load Balancer"
    elif "Nepal" in text:
        item_category = "Nepal"
        item_subcategory = "Cyber Security Issues"
    
    # AI Security Intel Categorization
    elif any(x in text for x in ["AI", "LLM", "GPT", "Machine Learning", "Model", "Deepfake", "Neural"]):
        item_category = "AI Security Intel"
        if any(x in text_lower for x in ["telecom", "telco", "5g", "noc", "soc", "core network", "enodeb", "gnodeb"]):
            item_subcategory = "Telecom"
        elif any(x in text_lower for x in ["prompt injection", "jailbreak", "ignore previous", "system-message", "role confusion", "gandalf", "dan mode"]):
            item_subcategory = "Prompt Injection"
        elif any(x in text_lower for x in ["model inversion", "membership inference", "extraction", "leakage", "context-window", "pii"]):
            item_subcategory = "Data Extraction"
        elif any(x in text_lower for x in ["adversarial", "evasion", "gradient", "foolbox", "cleverhans", "perturbation"]):
            item_subcategory = "Adversarial Attacks"
        elif any(x in text_lower for x in ["poisoning", "backdoor", "trojan", "pickle", "hugging face", "model weight", "badnets"]):
            item_subcategory = "Supply Chain Poisoning"
        elif any(x in text_lower for x in ["pentestgpt", "autogpt", "recon", "shodan", "nmap", "enumeration"]):
            item_subcategory = "AI-Assisted Recon"
        elif any(x in text_lower for x in ["deepfake", "voice clon", "vishing", "phishing", "elevenlabs", "vall-e"]):
            item_subcategory = "AI Social Engineering"
        elif any(x in text_lower for x in ["token stuffing", "dos", "resource drain", "billing fraud", "rag poisoning", "vector db"]):
            item_subcategory = "API & Platform Abuse"
        elif any(x in text_lower for x in ["langchain", "agent", "tool invocation", "function calling", "plugin"]):
            item_subcategory = "Agent Attacks"
        elif any(x in text_lower for x in ["malware", "polymorphic", "wormgpt", "fraudgpt", "blackmamba", "ransomware"]):
            item_subcategory = "AI Malware"
        elif any(x in text_lower for x in ["passgan", "password guessing", "mfa fatigue", "credential", "brute force"]):
            item_subcategory = "Credential Automation"
        else:
            item_subcategory = "General AI Security"
            
    return item_category, item_subcategory

def fetch_github_pocs():
    """
    Searches GitHub for PoCs and tools related to the dashboard categories.
    Runs every 4 hours.
    """
    global github_cache
    print(f"Fetching GitHub PoCs at {datetime.now()}...")
    
    new_pocs = []
    seen_urls = set()
    
    for query in GITHUB_QUERIES:
        try:
            # Search repositories
            url = f"https://api.github.com/search/repositories?q={query}&sort=updated&order=desc"
            response = requests.get(url, headers={"Accept": "application/vnd.github.v3+json"})
            
            if response.status_code == 200:
                data = response.json()
                for item in data.get('items', [])[:5]: # Top 5 per query to avoid noise
                    if item['html_url'] in seen_urls:
                        continue
                        
                    title = item['full_name']
                    description = item['description'] or "No description"
                    text_to_check = f"{title} {description} {query}"
                    
                    cat, subcat = categorize_item(text_to_check)
                    
                    new_pocs.append({
                        "id": item['html_url'],
                        "title": f"🛠️ {item['name']}: {description[:100]}...",
                        "summary": f"GitHub Tool/PoC: {description}. Stars: {item['stargazers_count']}. Updated: {item['updated_at']}",
                        "link": item['html_url'],
                        "published": item['updated_at'],
                        "source": "GitHub",
                        "category": cat,
                        "subcategory": subcat
                    })
                    seen_urls.add(item['html_url'])
            else:
                print(f"GitHub API Error {response.status_code}: {response.text}")
                
            time.sleep(2) # Respect rate limits
            
        except Exception as e:
            print(f"Error searching GitHub for {query}: {e}")
            
    github_cache = new_pocs
    print(f"Fetched {len(github_cache)} GitHub PoCs.")

def fetch_news():
    """
    Aggregates news from RSS feeds for the last 7 days.
    """
    global news_cache
    print(f"Fetching news at {datetime.now()} (Last 7 Days)...")
    
    new_items = []
    seen_links = set()

    # 1. RSS Feeds
    for feed_url in RSS_FEEDS:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries:
                if entry.link in seen_links:
                    continue
                
                title = entry.title
                summary = getattr(entry, 'summary', '')
                text_to_check = f"{title} {summary}"
                
                cat, subcat = categorize_item(text_to_check)

                new_items.append({
                    "id": entry.link,
                    "title": title,
                    "summary": summary,
                    "link": entry.link,
                    "published": entry.get('published', str(datetime.now())),
                    "source": feed.feed.get('title', 'RSS'),
                    "category": cat,
                    "subcategory": subcat
                })
                seen_links.add(entry.link)
        except Exception as e:
            print(f"Error fetching RSS {feed_url}: {e}")

    # Sort by date (naive sort for demo)
    news_cache = new_items
    print(f"Fetched {len(news_cache)} items.")

@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = BackgroundScheduler()
    scheduler.add_job(fetch_news, 'interval', minutes=10)
    scheduler.add_job(fetch_github_pocs, 'interval', hours=4)
    scheduler.start()
    
    # Initial fetch
    fetch_news() 
    # Run github fetch in background to not block startup
    import threading
    threading.Thread(target=fetch_github_pocs).start()
    
    yield
    scheduler.shutdown()

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"status": "VulnDashboard Backend Running"}

@app.get("/api/news")
def get_news(tag: str = None):
    # Combine and sort
    combined_feed = news_cache + github_cache
    # Simple sort by published date string (ISO format works well enough for string sort)
    combined_feed.sort(key=lambda x: x['published'], reverse=True)
    
    if tag:
        return [item for item in combined_feed if tag in item.get('tags', [])]
    return combined_feed

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
