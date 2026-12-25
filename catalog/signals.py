from django.db.models.signals import m2m_changed, post_delete, post_save
from django.db import transaction
from django.dispatch import receiver

from .cache import invalidate_catalog_cache
from .models import Category, Product, Tag


@receiver(post_save, sender=Product)
@receiver(post_delete, sender=Product)
@receiver(post_save, sender=Category)
@receiver(post_delete, sender=Category)
@receiver(post_save, sender=Tag)
@receiver(post_delete, sender=Tag)
def invalidate_after_catalog_change(**kwargs):
    transaction.on_commit(invalidate_catalog_cache, using=kwargs["using"])


@receiver(m2m_changed, sender=Product.tags.through)
def invalidate_after_product_tags_change(action, **kwargs):
    if action.startswith("post_"):
        transaction.on_commit(invalidate_catalog_cache, using=kwargs["using"])
