from decimal import Decimal

from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Category, Product, Tag


class ProductAPITests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.category = Category.objects.create(name="Audio", slug="audio")
        self.tag = Tag.objects.create(name="wireless")
        self.product = Product.objects.create(
            category=self.category,
            sku="HEADPHONE-1",
            name="Wireless headphones",
            price=Decimal("79.99"),
            stock=5,
        )
        self.product.tags.add(self.tag)

    def test_product_list_uses_bounded_queries_and_cache(self):
        with self.assertNumQueries(3):
            response = self.client.get("/api/v1/products/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"][0]["category"]["slug"], "audio")
        self.assertEqual(response.data["results"][0]["tags"], ["wireless"])

        with self.assertNumQueries(0):
            cached_response = self.client.get("/api/v1/products/")
        self.assertEqual(cached_response.data, response.data)

    def test_product_changes_invalidate_cached_list(self):
        first_response = self.client.get("/api/v1/products/")
        self.assertEqual(first_response.data["count"], 1)

        with self.captureOnCommitCallbacks(execute=True):
            Product.objects.create(
                category=self.category,
                sku="SPEAKER-1",
                name="Compact speaker",
                price=Decimal("49.00"),
                stock=0,
            )

        updated_response = self.client.get("/api/v1/products/")
        self.assertEqual(updated_response.data["count"], 2)

    def test_anonymous_product_create_invalidates_cached_list(self):
        self.client.get("/api/v1/products/")

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                "/api/v1/products/",
                {
                    "sku": "SPEAKER-2",
                    "name": "Studio speaker",
                    "category_id": self.category.id,
                    "price": "129.00",
                    "stock": 8,
                },
                format="json",
            )

        self.assertEqual(response.status_code, 201)
        updated_response = self.client.get("/api/v1/products/")
        self.assertEqual(updated_response.data["count"], 2)

    def test_price_and_stock_filters(self):
        response = self.client.get("/api/v1/products/?min_price=50&in_stock=true")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["sku"], "HEADPHONE-1")

    def test_invalid_price_filter_returns_validation_error(self):
        response = self.client.get("/api/v1/products/?min_price=not-a-price")

        self.assertEqual(response.status_code, 400)
