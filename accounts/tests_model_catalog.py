from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient

from Intelligent_agent.model_catalog import image_model_ids, merged_models, resolve_image_model
from accounts.models import ModelCatalogItem, ModelSystemConfig


class ModelCatalogConfigTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("admin_mc", "a@example.com", "pass1234")
        self.client = APIClient()
        self.client.force_login(self.admin)

    def test_add_custom_image_model_and_set_default(self):
        res = self.client.post(
            "/api/auth/admin/model-config/items/",
            {"kind": "image", "model_id": "relay-new-banana-x", "label": "Relay Banana X", "group": "nano-banana"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertIn("relay-new-banana-x", image_model_ids())
        labels = {m["id"]: m["label"] for m in merged_models("image")}
        self.assertEqual(labels["relay-new-banana-x"], "Relay Banana X")

        res = self.client.patch(
            "/api/auth/admin/model-config/",
            {"image_model": "relay-new-banana-x"},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(resolve_image_model(None), "relay-new-banana-x")
        cfg = ModelSystemConfig.get_solo()
        self.assertEqual(cfg.default_image_model, "relay-new-banana-x")

    def test_disable_builtin_and_delete_custom(self):
        ModelCatalogItem.objects.create(
            kind="chat",
            model_id="custom-chat-1",
            label="Custom Chat",
            enabled=True,
        )
        res = self.client.patch(
            "/api/auth/admin/model-config/items/",
            {"kind": "chat", "model_id": "gpt-4o", "enabled": False},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        ids = {m["id"] for m in merged_models("chat")}
        self.assertNotIn("gpt-4o", ids)
        self.assertIn("custom-chat-1", ids)

        res = self.client.delete("/api/auth/admin/model-config/items/?kind=chat&model_id=custom-chat-1")
        self.assertEqual(res.status_code, 200)
        ids = {m["id"] for m in merged_models("chat")}
        self.assertNotIn("custom-chat-1", ids)
