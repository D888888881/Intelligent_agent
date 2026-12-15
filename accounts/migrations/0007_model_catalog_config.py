from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0006_userprofile_preferred_marketplace_id"),
    ]

    operations = [
        migrations.CreateModel(
            name="ModelCatalogItem",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("kind", models.CharField(choices=[("chat", "对话"), ("vision", "识图"), ("image", "生图")], max_length=16)),
                ("model_id", models.CharField(max_length=128)),
                ("label", models.CharField(max_length=128)),
                ("group", models.CharField(blank=True, default="", help_text="生图模型分组，如 nano-banana / gpt-image", max_length=64)),
                ("enabled", models.BooleanField(default=True)),
                ("sort_order", models.IntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "ordering": ["kind", "sort_order", "id"],
                "unique_together": {("kind", "model_id")},
            },
        ),
        migrations.CreateModel(
            name="ModelSystemConfig",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("default_chat_model", models.CharField(blank=True, default="", max_length=128)),
                ("default_vision_model", models.CharField(blank=True, default="", max_length=128)),
                ("default_image_model", models.CharField(blank=True, default="", max_length=128)),
                ("disabled_builtins", models.JSONField(blank=True, default=dict)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "verbose_name": "模型系统配置",
            },
        ),
    ]
