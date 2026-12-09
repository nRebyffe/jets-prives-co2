"""Client minimal pour l'API REST OpenSky (authentification OAuth2).

Identifiants : variables d'environnement OPENSKY_CLIENT_ID / OPENSKY_CLIENT_SECRET
(créées dans ton compte OpenSky). Ne jamais les écrire dans le code ni les commit.
"""
import os
import time

import requests

TOKEN_URL = (
    "https://auth.opensky-network.org/auth/realms/opensky-network"
    "/protocol/openid-connect/token"
)
API = "https://opensky-network.org/api"


class OpenSky:
    def __init__(self, client_id=None, client_secret=None):
        self.client_id = client_id or os.environ.get("OPENSKY_CLIENT_ID")
        self.client_secret = client_secret or os.environ.get("OPENSKY_CLIENT_SECRET")
        if not (self.client_id and self.client_secret):
            raise SystemExit(
                "Définis OPENSKY_CLIENT_ID et OPENSKY_CLIENT_SECRET (voir README)."
            )
        self._token, self._expires = None, 0.0

    def _auth(self):
        if self._token is None or time.time() > self._expires:
            r = requests.post(
                TOKEN_URL,
                data={
                    "grant_type": "client_credentials",
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                },
                timeout=30,
            )
            r.raise_for_status()
            self._token = r.json()["access_token"]
            self._expires = time.time() + 25 * 60  # le token expire à 30 min
        return {"Authorization": f"Bearer {self._token}"}

    def departures(self, airport: str, begin: int, end: int, retries: int = 4):
        """Départs d'un aéroport (ICAO) entre deux timestamps UNIX (max 2 jours)."""
        for attempt in range(retries):
            r = requests.get(
                f"{API}/flights/departure",
                params={"airport": airport, "begin": begin, "end": end},
                headers=self._auth(),
                timeout=60,
            )
            if r.status_code == 404:  # aucun vol
                return []
            if r.status_code == 401:  # token expiré
                self._token = None
                continue
            if r.status_code == 429:  # crédits épuisés
                wait = int(r.headers.get("X-Rate-Limit-Retry-After-Seconds", "0"))
                raise SystemExit(
                    f"Crédits OpenSky épuisés. Réessaie dans ~{wait // 3600} h "
                    f"({wait} s). Les fichiers déjà collectés sont conservés."
                )
            if r.status_code >= 500:
                time.sleep(5 * (attempt + 1))
                continue
            r.raise_for_status()
            return r.json()
        raise RuntimeError(f"Échec de la requête pour {airport}")
