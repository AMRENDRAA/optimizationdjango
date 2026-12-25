# Scaleable Product Catalog API

A standalone Django REST Framework project demonstrating indexed catalog
queries, bounded pagination, relation-aware serialization, Redis response
caching, and cache invalidation when catalog data changes.

## Run with Docker Compose

From this directory:

```sh
cp .env.example .env
docker compose up --build
```

The API is available at `http://localhost:8000/api/v1/`. Compose starts
PostgreSQL and Redis, applies migrations, and runs Gunicorn. Change the local
values in `.env` before exposing this service beyond your machine; use a
strong `SECRET_KEY` and database password, and set `DEBUG=0`.

## Endpoints

- `GET /api/v1/products/` — paginated products
- `GET /api/v1/products/{id}/` — product detail
- `GET /api/v1/categories/` — categories
- `GET /api/v1/categories/{id}/` — category detail
- Anyone can create, update, or delete products for now. Do not expose this
  unauthenticated write access beyond a trusted development environment.

Product list filters include `category` (slug), `sku`, `min_price`,
`max_price`, and `in_stock=true|false`. Ordering is limited to `created_at`,
`name`, and `price`. Pagination defaults to 50 products and caps requested
page sizes at 100.

Create an admin user with:

```sh
docker compose exec api python manage.py createsuperuser
```

## Performance choices

- Product list/detail queries use `select_related("category")` and
  `prefetch_related("tags")` to avoid per-row relation queries.
- Database indexes support category/date ordering, price and stock filtering;
  SKU uniqueness provides an index for exact SKU lookups.
- Responses are cached by URL/query string and cache version. Product,
  category, tag, and tag-relation changes advance the version so stale catalog
  responses are not served after normal model writes.
- List responses are paginated to bound database and serialization work.

Bulk ORM updates bypass Django model signals. Code paths that use `update()`
or `bulk_update()` must call `catalog.cache.invalidate_catalog_cache()`
after committing the change.

## Tests and latency measurement

Run tests locally with SQLite and an in-memory cache:

```sh
python manage.py test
```

With Compose running, measure the actual HTTP endpoint:

```sh
python load_test.py --requests 500 --concurrency 25
```

The script reports p50, p95, maximum latency, and HTTP failures. A p95 below
200 ms is a measurement target, not a guarantee: it depends on the host,
dataset size, cache warmness, and load profile. Tune and re-measure against
the deployment environment.
