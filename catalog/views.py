from decimal import Decimal, InvalidOperation

from django.db.models import Q
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter

from .cache import cache_catalog_response
from .models import Category, Product
from .serializers import CategorySerializer, ProductSerializer


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    @cache_catalog_response("categories")
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @cache_catalog_response("categories")
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    filter_backends = [OrderingFilter]
    ordering_fields = ["created_at", "name", "price"]
    ordering = ["-created_at"]

    def get_queryset(self):
        queryset = Product.objects.select_related("category").prefetch_related("tags")
        params = self.request.query_params

        if category := params.get("category"):
            queryset = queryset.filter(category__slug=category)
        if sku := params.get("sku"):
            queryset = queryset.filter(sku=sku)

        min_price = self._parse_price(params.get("min_price"), "min_price")
        max_price = self._parse_price(params.get("max_price"), "max_price")
        if min_price is not None and max_price is not None and min_price > max_price:
            raise ValidationError(
                {"min_price": "Must be less than or equal to max_price."}
            )
        if min_price is not None:
            queryset = queryset.filter(price__gte=min_price)
        if max_price is not None:
            queryset = queryset.filter(price__lte=max_price)

        in_stock = params.get("in_stock")
        if in_stock is not None:
            if in_stock.lower() not in {"true", "false"}:
                raise ValidationError({"in_stock": "Use 'true' or 'false'."})
            queryset = queryset.filter(
                Q(stock__gt=0) if in_stock.lower() == "true" else Q(stock=0)
            )

        return queryset

    @staticmethod
    def _parse_price(raw_value, field_name):
        if raw_value is None:
            return None
        try:
            price = Decimal(raw_value)
        except InvalidOperation:
            raise ValidationError({field_name: "Enter a valid decimal amount."})
        if not price.is_finite() or price < 0:
            raise ValidationError({field_name: "Enter a non-negative amount."})
        return price

    @cache_catalog_response("products")
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @cache_catalog_response("products")
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)
