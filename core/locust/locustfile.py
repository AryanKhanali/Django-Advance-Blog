"""
Locust load test for the Blog API described by the uploaded Swagger 2.0 schema.

Run locally:
    pip install locust
    locust -f locustfile.py --host http://127.0.0.1:8000

Run against Docker Compose (if the Django service is named "backend"):
    locust -f locustfile.py --host http://backend:8000

Optional environment variables:
    ACCESS_TOKEN       JWT access token; sends Authorization: Bearer <token>
    BASIC_USERNAME    Basic-auth username (used only if both username/password are set)
    BASIC_PASSWORD    Basic-auth password
    CATEGORY_ID       Category ID to use for category-filtered post requests
    POST_ID           Fallback post ID if the API returns no posts
    SEARCH_TERM       Search term for the post search endpoint
    LOCUST_READ_ONLY  Defaults to 1. This script intentionally does not create,
                      update, or delete records.
"""

import os
import random

from locust import HttpUser, between, task


def env_int(name, default):
    try:
        return int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


class BlogAPIUser(HttpUser):
    # Think time between tasks; adjust to model your expected user behavior.
    wait_time = between(1, 3)

    def on_start(self):
        self.post_ids = []
        self.category_ids = []

        access_token = os.getenv("ACCESS_TOKEN")
        basic_username = os.getenv("BASIC_USERNAME")
        basic_password = os.getenv("BASIC_PASSWORD")

        if access_token:
            self.client.headers.update(
                {"Authorization": f"Bearer {access_token}"}
            )
        elif basic_username and basic_password:
            self.client.auth = (basic_username, basic_password)

        # Warm-up / discover IDs for detail and filtered requests.
        with self.client.get(
            "/blog/api/v1/category/",
            name="/blog/api/v1/category/ [warm-up]",
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    if isinstance(data, list):
                        self.category_ids = [
                            item["id"] for item in data
                            if isinstance(item, dict) and item.get("id") is not None
                        ]
                    elif isinstance(data, dict) and isinstance(data.get("results"), list):
                        self.category_ids = [
                            item["id"] for item in data["results"]
                            if isinstance(item, dict) and item.get("id") is not None
                        ]
                    response.success()
                except (ValueError, TypeError, KeyError):
                    response.failure("Could not parse category response")
            else:
                response.failure(f"Category warm-up returned {response.status_code}")

        with self.client.get(
            "/blog/api/v1/post/",
            params={"page": 1},
            name="/blog/api/v1/post/ [warm-up]",
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    results = data.get("results", []) if isinstance(data, dict) else data
                    if isinstance(results, list):
                        self.post_ids = [
                            item["id"] for item in results
                            if isinstance(item, dict) and item.get("id") is not None
                        ]
                    response.success()
                except (ValueError, TypeError, KeyError):
                    response.failure("Could not parse post-list response")
            else:
                response.failure(f"Post warm-up returned {response.status_code}")

        fallback_post_id = os.getenv("POST_ID")
        if not self.post_ids and fallback_post_id:
            self.post_ids = [fallback_post_id]

        configured_category = os.getenv("CATEGORY_ID")
        if configured_category:
            self.category_ids = [configured_category] + self.category_ids

    @task(5)
    def list_posts(self):
        self.client.get(
            "/blog/api/v1/post/",
            name="/blog/api/v1/post/",
        )

    @task(3)
    def paginate_posts(self):
        # The Swagger schema exposes a page query parameter.
        page = random.randint(1, 5)
        self.client.get(
            "/blog/api/v1/post/",
            params={"page": page},
            name="/blog/api/v1/post/ [page]",
        )

    @task(2)
    def filter_posts(self):
        params = {
            "status": random.choice(["true", "false"]),
            "ordering": random.choice(["created_date", "-created_date"]),
        }

        search_term = os.getenv("SEARCH_TERM")
        if search_term:
            params["search"] = search_term

        if self.category_ids and random.random() < 0.7:
            params["category"] = str(random.choice(self.category_ids))

        self.client.get(
            "/blog/api/v1/post/",
            params=params,
            name="/blog/api/v1/post/ [filters]",
        )

    @task(3)
    def get_post_detail(self):
        if not self.post_ids:
            # No known ID: avoid generating random 404s that distort the test.
            return

        post_id = random.choice(self.post_ids)
        self.client.get(
            f"/blog/api/v1/post/{post_id}/",
            name="/blog/api/v1/post/[id]/",
        )

    @task(2)
    def list_categories(self):
        self.client.get(
            "/blog/api/v1/category/",
            name="/blog/api/v1/category/",
        )

    @task(1)
    def get_category_detail(self):
        if not self.category_ids:
            return

        category_id = random.choice(self.category_ids)
        self.client.get(
            f"/blog/api/v1/category/{category_id}/",
            name="/blog/api/v1/category/[id]/",
        )
