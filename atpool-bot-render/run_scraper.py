"""
Scheduler for the scraper. Two ways to use it:

1) Built-in loop (simplest — just leave it running in a terminal):
     python run_scraper.py
   Interval controlled by SCRAPE_INTERVAL_HOURS in .env (default 6).

2) cron (more robust on a machine that's always on). Add:
     0 */6 * * * cd /path/to/atpool-bot && /usr/bin/python3 -m app.scraper
"""
import os
import time
from dotenv import load_dotenv
from app import scraper

load_dotenv()
INTERVAL_H = float(os.getenv("SCRAPE_INTERVAL_HOURS", 6))

if __name__ == "__main__":
    print(f"[scheduler] scraping every {INTERVAL_H}h. Ctrl-C to stop.")
    while True:
        try:
            scraper.run()
        except Exception as e:
            print("[scheduler] scrape error:", e)
        time.sleep(INTERVAL_H * 3600)
