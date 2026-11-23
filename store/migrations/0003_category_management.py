
from django.db import migrations, models
import django.db.models.deletion


def move_products_to_categories(apps, schema_editor):
    Category = apps.get_model('store', 'Category')
    Product = apps.get_model('store', 'Product')

    category_data = [
        ('MEN', 'Men', 'men'),
        ('WOMEN', 'Women', 'women'),
        ('KIDS', 'Kids', 'kids'),
        ('MATERNITY', 'Maternity', 'maternity'),
    ]

    categories = {}

    for code, name, slug in category_data:
        category, created = Category.objects.get_or_create(
            slug=slug,
            defaults={'name': name, 'is_active': True}
        )
        categories[code] = category

    for product in Product.objects.all().iterator():
        category = categories.get(product.category)

        if category is None:
            category, created = Category.objects.get_or_create(
                name=product.category.title(),
                defaults={'slug': product.category.lower()}
            )

        product.category_new_id = category.pk
        product.save(update_fields=['category_new'])


def restore_product_categories(apps, schema_editor):
    Product = apps.get_model('store', 'Product')

    for product in Product.objects.select_related('category_new').iterator():
        product.category = product.category_new.slug.upper()
        product.save(update_fields=['category'])


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0002_commerce_models'),
    ]

    operations = [
        migrations.CreateModel(
            name='Category',
            fields=[
                ('id', models.BigAutoField(
                    auto_created=True,
                    primary_key=True,
                    serialize=False,
                    verbose_name='ID'
                )),
                ('name', models.CharField(max_length=120, unique=True)),
                ('slug', models.SlugField(
                    max_length=120,
                    unique=True,
                    blank=True
                )),
                ('description', models.TextField(blank=True)),
                ('image_url', models.URLField(blank=True)),
                ('image_path', models.CharField(max_length=255, blank=True)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['name'],
                'verbose_name_plural': 'Categories',
            },
        ),

        migrations.AddField(
            model_name='product',
            name='category_new',
            field=models.ForeignKey(
                to='store.category',
                on_delete=django.db.models.deletion.PROTECT,
                related_name='products',
                null=True,
                blank=True,
            ),
        ),

        migrations.RunPython(
            move_products_to_categories,
            restore_product_categories,
        ),

        migrations.RemoveField(
            model_name='product',
            name='category',
        ),

        migrations.RenameField(
            model_name='product',
            old_name='category_new',
            new_name='category',
        ),

        migrations.AlterField(
            model_name='product',
            name='category',
            field=models.ForeignKey(
                to='store.category',
                on_delete=django.db.models.deletion.PROTECT,
                related_name='products',
            ),
        ),
    ]
