from django.apps import AppConfig


class CafeConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'cafe'

    def ready(self):
        from django.db.models.signals import post_migrate
        post_migrate.connect(create_default_owner, sender=self)


def create_default_owner(sender, **kwargs):
    from django.contrib.auth.models import User
    from django.conf import settings

    email = getattr(settings, 'OWNER_EMAIL', None)
    if email and not User.objects.filter(email=email).exists():
        User.objects.create_superuser(
            username='owner',
            email=email,
            password=getattr(settings, 'OWNER_DEFAULT_PASSWORD', 'admin123'),
            first_name='Owner',
            last_name='Caffe',
        )

    # Create default categories
    from cafe.models import Category
    defaults = ['Makanan', 'Minuman', 'Kopi', 'Snack']
    for cat in defaults:
        Category.objects.get_or_create(nama=cat)
