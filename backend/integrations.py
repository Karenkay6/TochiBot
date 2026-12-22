import os
import httpx

class IntegrationError(Exception):
    pass

class Client:
    def request(self, url, token=None, params=None, payload=None, headers=None):
        h = dict(headers or {})
        if token:
            h["Authorization"] = "Bearer " + token
        try:
            with httpx.Client(timeout=15) as client:
                r = client.request("POST" if payload is not None else "GET", url,
                                   headers=h, params=params, json=payload)
                r.raise_for_status()
                data = r.json()
                if not isinstance(data, (dict, list)):
                    raise ValueError("Invalid response")
                return data
        except (httpx.HTTPError, ValueError) as exc:
            raise IntegrationError("External service unavailable or invalid response") from exc

    def required(self, key):
        value = os.getenv(key)
        if not value:
            raise IntegrationError(key + " is not configured")
        return value

    def canvas(self):
        return self.request(self.required("CANVAS_URL").rstrip("/") + "/api/v1/users/self/todo",
                            self.required("CANVAS_TOKEN"))

    def calendar(self):
        from datetime import datetime, timezone
        return self.request("https://www.googleapis.com/calendar/v3/calendars/primary/events",
                            self.required("GOOGLE_ACCESS_TOKEN"),
                            {"timeMin": datetime.now(timezone.utc).isoformat(), "singleEvents": "true", "orderBy": "startTime", "maxResults": 30})

    def gmail(self):
        token = self.required("GOOGLE_ACCESS_TOKEN")
        base = "https://gmail.googleapis.com/gmail/v1/users/me/messages"
        data = self.request(base, token, {"q": "is:unread", "maxResults": 10})
        return [self.request(base + "/" + m["id"], token, {"format": "metadata", "metadataHeaders": ["Subject", "From"]}) for m in data.get("messages", [])]

    def weather(self, city):
        return self.request("https://api.openweathermap.org/data/2.5/weather",
                            params={"q": city, "appid": self.required("WEATHER_API_KEY"), "units": "imperial"})

    def search(self, query):
        return self.request("https://api.search.brave.com/res/v1/web/search",
                            params={"q": query, "count": 5}, headers={"X-Subscription-Token": self.required("BRAVE_API_KEY")})

    def chat(self, messages):
        data = self.request("https://api.openai.com/v1/chat/completions",
                            self.required("OPENAI_API_KEY"), payload={"model": os.getenv("OPENAI_MODEL", "gpt-4.1-mini"), "messages": messages})
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise IntegrationError("Invalid AI response") from exc
