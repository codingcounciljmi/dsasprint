import os
import requests
import logging
from config import Config

logger = logging.getLogger(__name__)

class SupabaseTable:
    def __init__(self, base_url, table_name, headers):
        self.url = f"{base_url}/rest/v1/{table_name}"
        self.headers = headers

    def select(self, select_query="*"):
        try:
            resp = requests.get(f"{self.url}?select={select_query}", headers=self.headers)
            if resp.status_code == 200:
                return resp.json()
            logger.error(f"Supabase GET {self.url} error: {resp.status_code} - {resp.text}")
            return None
        except Exception as e:
            logger.error(f"Supabase GET {self.url} exception: {e}")
            return None

    def get_by_id(self, pk_value, pk_name="id"):
        try:
            resp = requests.get(f"{self.url}?{pk_name}=eq.{pk_value}", headers=self.headers)
            if resp.status_code == 200:
                data = resp.json()
                return data[0] if data else None
            logger.error(f"Supabase GET by ID {self.url} error: {resp.status_code} - {resp.text}")
            return None
        except Exception as e:
            logger.error(f"Supabase GET by ID {self.url} exception: {e}")
            return None

    def get_by_filter(self, filter_query):
        # e.g., filter_query = "uid=eq.some-uid"
        try:
            resp = requests.get(f"{self.url}?{filter_query}", headers=self.headers)
            if resp.status_code == 200:
                return resp.json()
            logger.error(f"Supabase GET filter {self.url} error: {resp.status_code} - {resp.text}")
            return None
        except Exception as e:
            logger.error(f"Supabase GET filter {self.url} exception: {e}")
            return None

    def upsert(self, data, pk_name="id"):
        # For upsert in PostgREST, we POST/PUT with resolution=merge-duplicates header
        headers = self.headers.copy()
        headers["Prefer"] = "resolution=merge-duplicates,return=representation"
        try:
            resp = requests.post(self.url, json=data, headers=headers)
            if resp.status_code in [200, 201]:
                return True
            logger.error(f"Supabase UPSERT {self.url} error: {resp.status_code} - {resp.text}")
            return False
        except Exception as e:
            logger.error(f"Supabase UPSERT {self.url} exception: {e}")
            return False

    def delete(self, pk_value, pk_name="id"):
        try:
            resp = requests.delete(f"{self.url}?{pk_name}=eq.{pk_value}", headers=self.headers)
            if resp.status_code in [200, 204]:
                return True
            logger.error(f"Supabase DELETE {self.url} error: {resp.status_code} - {resp.text}")
            return False
        except Exception as e:
            logger.error(f"Supabase DELETE {self.url} exception: {e}")
            return False

class SupabaseClient:
    def __init__(self):
        self.url = Config.SUPABASE_URL.rstrip('/') if Config.SUPABASE_URL else None
        self.anon_key = Config.SUPABASE_ANON_KEY
        
        if not self.url or not self.anon_key:
            logger.warning("Supabase URL or Anon Key is missing. Supabase service is disabled.")
            self.enabled = False
            self.headers = {}
        else:
            self.enabled = True
            self.headers = {
                "apikey": self.anon_key,
                "Authorization": f"Bearer {self.anon_key}",
                "Content-Type": "application/json",
                "Prefer": "return=representation"
            }

    def table(self, table_name):
        if not self.enabled:
            return None
        return SupabaseTable(self.url, table_name, self.headers)

# Singleton client instance
_supabase_client = None

def get_supabase_client():
    global _supabase_client
    if _supabase_client is None:
        _supabase_client = SupabaseClient()
    return _supabase_client if _supabase_client.enabled else None
