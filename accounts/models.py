from django.conf import settings
from django.db import models


class ModelCatalogItem(models.Model):
    """手动新增的中转站模型（或对内置模型的覆盖项）。"""

    class Kind(models.TextChoices):
        CHAT = "chat", "对话"
        VISION = "vision", "识图"
        IMAGE = "image", "生图"

    kind = models.CharField(max_length=16, choices=Kind.choices)
    model_id = models.CharField(max_length=128)
    label = models.CharField(max_length=128)
    group = models.CharField(
        max_length=64,
        blank=True,
        default="",
        help_text="生图模型分组，如 nano-banana / gpt-image",
    )
    enabled = models.BooleanField(default=True)
    sort_order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("kind", "model_id")]
        ordering = ["kind", "sort_order", "id"]

    def __str__(self) -> str:
        return f"{self.kind}:{self.model_id}"


class ModelSystemConfig(models.Model):
    """全局模型默认值与内置模型停用列表（单例 pk=1）。"""

    default_chat_model = models.CharField(max_length=128, blank=True, default="")
    default_vision_model = models.CharField(max_length=128, blank=True, default="")
    default_image_model = models.CharField(max_length=128, blank=True, default="")
    # {"chat": ["id"], "vision": [], "image": []}
    disabled_builtins = models.JSONField(default=dict, blank=True)
    # 产品一致性质检（默认关闭，超管在「模型配置」里调节）
    fidelity_check_enabled = models.BooleanField(default=False)
    fidelity_threshold = models.PositiveSmallIntegerField(default=80)  # 通过分数线 0-100
    fidelity_max_retries = models.PositiveSmallIntegerField(default=2)  # 不合格最多重试次数
    scene_ref_images = models.PositiveSmallIntegerField(default=3)  # 场景/使用镜最多附几张参考图
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "模型系统配置"

    def __str__(self) -> str:
        return "ModelSystemConfig"

    @classmethod
    def get_solo(cls) -> "ModelSystemConfig":
        obj, _ = cls.objects.get_or_create(pk=1)
        if not isinstance(obj.disabled_builtins, dict):
            obj.disabled_builtins = {}
            obj.save(update_fields=["disabled_builtins"])
        return obj


class UserProfile(models.Model):
    class ApprovalStatus(models.TextChoices):
        PENDING = "pending", "待审批"
        APPROVED = "approved", "已通过"
        REJECTED = "rejected", "已拒绝"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    approval_status = models.CharField(
        max_length=16,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.APPROVED,
    )
    real_name = models.CharField(max_length=64, blank=True, default="")
    default_image_count = models.PositiveSmallIntegerField(default=9)
    daily_image_quota = models.PositiveIntegerField(default=200)
    preferred_chat_model = models.CharField(max_length=64, blank=True, default="")
    preferred_image_model = models.CharField(max_length=64, blank=True, default="")
    preferred_vision_model = models.CharField(max_length=64, blank=True, default="")
    preferred_marketplace_id = models.CharField(max_length=32, blank=True, default="tk_shop_mx")

    def __str__(self) -> str:
        return f"Profile({self.user.username})"
