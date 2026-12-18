from datetime import datetime

from django.contrib.auth import login, logout
from django.contrib.auth.models import User
from django.db.models import Q
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from Intelligent_agent.model_catalog import (
    admin_model_config_payload,
    catalog_payload,
    chat_model_ids,
    image_model_ids,
    vision_model_ids,
)

from .admin_usage_stats import compute_admin_usage_stats
from .models import ModelCatalogItem, ModelSystemConfig, UserProfile
from .permissions import IsSuperUser
from .serializers import (
    AdminPendingUserSerializer,
    AdminUserSerializer,
    AdminUserUpdateSerializer,
    LoginSerializer,
    PreferencesSerializer,
    RegisterSerializer,
    UserSerializer,
)


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {
                "detail": "注册申请已提交，请等待超级管理员审批通过后再登录。",
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        login(request, user)
        return Response(UserSerializer(user).data)


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response({"detail": "已退出"})


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class ModelCatalogView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        profile = None
        if request.user.is_authenticated:
            profile, _ = UserProfile.objects.get_or_create(user=request.user)
        return Response(catalog_payload(profile))


class PreferencesView(APIView):
    def get(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        return Response(catalog_payload(profile))

    def patch(self, request):
        serializer = PreferencesSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        data = serializer.validated_data
        if "chat_model" in data:
            profile.preferred_chat_model = data["chat_model"] or ""
        if "image_model" in data:
            profile.preferred_image_model = data["image_model"] or ""
        if "vision_model" in data:
            profile.preferred_vision_model = data["vision_model"] or ""
        if "default_image_count" in data:
            profile.default_image_count = data["default_image_count"]
        if "marketplace_id" in data:
            profile.preferred_marketplace_id = data["marketplace_id"] or "tk_shop_mx"
        profile.save()
        return Response(
            {
                "user": UserSerializer(request.user).data,
                "catalog": catalog_payload(profile),
            }
        )


@ensure_csrf_cookie
def csrf_cookie_view(request):
    from django.http import JsonResponse

    return JsonResponse({"detail": "CSRF cookie set"})


class AdminPendingRegistrationsView(APIView):
    permission_classes = [IsSuperUser]

    def get(self, request):
        users = (
            User.objects.filter(profile__approval_status=UserProfile.ApprovalStatus.PENDING)
            .select_related("profile")
            .order_by("date_joined")
        )
        return Response(AdminPendingUserSerializer(users, many=True).data)


class AdminPendingCountView(APIView):
    permission_classes = [IsSuperUser]

    def get(self, request):
        count = User.objects.filter(profile__approval_status=UserProfile.ApprovalStatus.PENDING).count()
        return Response({"count": count})


class AdminRegistrationApproveView(APIView):
    permission_classes = [IsSuperUser]

    def post(self, request, user_id: int):
        user = User.objects.filter(pk=user_id).select_related("profile").first()
        if not user:
            return Response({"detail": "用户不存在"}, status=status.HTTP_404_NOT_FOUND)
        profile, _ = UserProfile.objects.get_or_create(user=user)
        if profile.approval_status != UserProfile.ApprovalStatus.PENDING:
            return Response({"detail": "该用户不在待审批状态"}, status=status.HTTP_400_BAD_REQUEST)
        user.is_active = True
        user.save(update_fields=["is_active"])
        profile.approval_status = UserProfile.ApprovalStatus.APPROVED
        profile.save(update_fields=["approval_status"])
        return Response(AdminUserSerializer(user).data)


class AdminRegistrationRejectView(APIView):
    permission_classes = [IsSuperUser]

    def post(self, request, user_id: int):
        user = User.objects.filter(pk=user_id).select_related("profile").first()
        if not user:
            return Response({"detail": "用户不存在"}, status=status.HTTP_404_NOT_FOUND)
        if user.is_superuser:
            return Response({"detail": "不能拒绝超级管理员"}, status=status.HTTP_400_BAD_REQUEST)
        profile, _ = UserProfile.objects.get_or_create(user=user)
        user.is_active = False
        user.save(update_fields=["is_active"])
        profile.approval_status = UserProfile.ApprovalStatus.REJECTED
        profile.save(update_fields=["approval_status"])
        return Response(AdminUserSerializer(user).data)


class AdminUsageStatsView(APIView):
    permission_classes = [IsSuperUser]

    def get(self, request):
        period = (request.GET.get("period") or "day").strip().lower()
        if period not in ("day", "week", "month"):
            period = "day"

        anchor = None
        anchor_raw = (request.GET.get("anchor") or "").strip()
        if anchor_raw:
            try:
                anchor = datetime.strptime(anchor_raw, "%Y-%m-%d").date()
            except ValueError:
                return Response({"detail": "anchor 须为 YYYY-MM-DD"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            page = max(1, int(request.GET.get("page", 1)))
        except (TypeError, ValueError):
            page = 1
        try:
            page_size = int(request.GET.get("page_size", 20))
        except (TypeError, ValueError):
            page_size = 20

        q = (request.GET.get("q") or "").strip()
        include_super = (request.GET.get("include_superusers") or "true").lower() not in (
            "0",
            "false",
            "no",
        )

        payload = compute_admin_usage_stats(
            period=period,
            anchor=anchor or timezone.localdate(),
            q=q,
            page=page,
            page_size=page_size,
            include_superusers=include_super,
        )
        return Response(payload)


class AdminUsersView(APIView):
    permission_classes = [IsSuperUser]

    def get(self, request):
        try:
            page = max(1, int(request.GET.get("page", 1)))
        except (TypeError, ValueError):
            page = 1
        try:
            page_size = int(request.GET.get("page_size", 10))
        except (TypeError, ValueError):
            page_size = 10
        page_size = min(50, max(1, page_size))

        q = (request.GET.get("q") or "").strip()
        active_filter = (request.GET.get("is_active") or "all").lower()

        qs = User.objects.select_related("profile").order_by("-date_joined")
        if q:
            qs = qs.filter(Q(username__icontains=q) | Q(profile__real_name__icontains=q))
        if active_filter == "true":
            qs = qs.filter(is_active=True)
        elif active_filter == "false":
            qs = qs.filter(is_active=False)

        total = qs.count()
        total_pages = max(1, (total + page_size - 1) // page_size)
        if page > total_pages:
            page = total_pages
        offset = (page - 1) * page_size
        users = qs[offset : offset + page_size]

        return Response(
            {
                "count": total,
                "page": page,
                "page_size": page_size,
                "total_pages": total_pages,
                "results": AdminUserSerializer(users, many=True).data,
            }
        )


class AdminUserDetailView(APIView):
    permission_classes = [IsSuperUser]

    def patch(self, request, user_id: int):
        user = User.objects.filter(pk=user_id).select_related("profile").first()
        if not user:
            return Response({"detail": "用户不存在"}, status=status.HTTP_404_NOT_FOUND)
        serializer = AdminUserUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        profile, _ = UserProfile.objects.get_or_create(user=user)

        if "is_active" in data and not user.is_superuser:
            user.is_active = data["is_active"]
            user.save(update_fields=["is_active"])
        elif "is_active" in data and user.is_superuser and not data["is_active"]:
            return Response({"detail": "不能禁用超级管理员"}, status=status.HTTP_400_BAD_REQUEST)

        if "approval_status" in data and not user.is_superuser:
            profile.approval_status = data["approval_status"]
            if data["approval_status"] == UserProfile.ApprovalStatus.APPROVED:
                user.is_active = True
                user.save(update_fields=["is_active"])
            elif data["approval_status"] in (
                UserProfile.ApprovalStatus.PENDING,
                UserProfile.ApprovalStatus.REJECTED,
            ):
                user.is_active = False
                user.save(update_fields=["is_active"])
            profile.save(update_fields=["approval_status"])

        profile_fields = []
        if "real_name" in data:
            profile.real_name = (data["real_name"] or "").strip()
            profile_fields.append("real_name")
        if "daily_image_quota" in data:
            profile.daily_image_quota = data["daily_image_quota"]
            profile_fields.append("daily_image_quota")
        if "default_image_count" in data:
            profile.default_image_count = data["default_image_count"]
            profile_fields.append("default_image_count")
        if profile_fields:
            profile.save(update_fields=profile_fields)

        user.refresh_from_db()
        return Response(AdminUserSerializer(user).data)


def _normalize_model_id(raw: str) -> str:
    return (raw or "").strip()


class AdminModelConfigView(APIView):
    """超管：查看模型目录与系统默认模型。"""

    permission_classes = [IsSuperUser]

    def get(self, request):
        return Response(admin_model_config_payload())

    def patch(self, request):
        """更新系统默认模型。"""
        cfg = ModelSystemConfig.get_solo()
        data = request.data or {}
        fields = []
        chat = _normalize_model_id(data.get("chat_model", cfg.default_chat_model))
        vision = _normalize_model_id(data.get("vision_model", cfg.default_vision_model))
        image = _normalize_model_id(data.get("image_model", cfg.default_image_model))
        if "chat_model" in data:
            if chat and chat not in chat_model_ids():
                return Response({"detail": f"对话模型不存在或未启用：{chat}"}, status=status.HTTP_400_BAD_REQUEST)
            cfg.default_chat_model = chat
            fields.append("default_chat_model")
        if "vision_model" in data:
            if vision and vision not in vision_model_ids():
                return Response({"detail": f"识图模型不存在或未启用：{vision}"}, status=status.HTTP_400_BAD_REQUEST)
            cfg.default_vision_model = vision
            fields.append("default_vision_model")
        if "image_model" in data:
            if image and image not in image_model_ids():
                return Response({"detail": f"生图模型不存在或未启用：{image}"}, status=status.HTTP_400_BAD_REQUEST)
            cfg.default_image_model = image
            fields.append("default_image_model")

        fid = data.get("fidelity")
        if isinstance(fid, dict):
            from Intelligent_agent.model_catalog import FIDELITY_LIMITS

            if "enabled" in fid:
                raw = fid["enabled"]
                cfg.fidelity_check_enabled = (
                    raw if isinstance(raw, bool) else str(raw).strip().lower() in ("1", "true", "yes", "on")
                )
                fields.append("fidelity_check_enabled")
            for key, attr in (
                ("threshold", "fidelity_threshold"),
                ("max_retries", "fidelity_max_retries"),
                ("scene_ref_images", "scene_ref_images"),
            ):
                if key not in fid:
                    continue
                lo, hi = FIDELITY_LIMITS[key]
                try:
                    num = int(fid[key])
                except (TypeError, ValueError):
                    return Response({"detail": f"{key} 必须是整数"}, status=status.HTTP_400_BAD_REQUEST)
                if not lo <= num <= hi:
                    return Response(
                        {"detail": f"{key} 取值范围 {lo}–{hi}"}, status=status.HTTP_400_BAD_REQUEST
                    )
                setattr(cfg, attr, num)
                fields.append(attr)
        if fields:
            cfg.save(update_fields=fields + ["updated_at"])
        return Response(admin_model_config_payload())


class AdminModelCatalogItemView(APIView):
    """超管：新增 / 修改手动模型，或停用内置模型。"""

    permission_classes = [IsSuperUser]

    def post(self, request):
        data = request.data or {}
        kind = (data.get("kind") or "").strip()
        if kind not in (ModelCatalogItem.Kind.CHAT, ModelCatalogItem.Kind.VISION, ModelCatalogItem.Kind.IMAGE):
            return Response({"detail": "kind 须为 chat / vision / image"}, status=status.HTTP_400_BAD_REQUEST)
        model_id = _normalize_model_id(data.get("model_id"))
        label = (data.get("label") or "").strip() or model_id
        group = (data.get("group") or "").strip()
        if not model_id:
            return Response({"detail": "请填写模型 ID"}, status=status.HTTP_400_BAD_REQUEST)
        if len(model_id) > 128 or len(label) > 128:
            return Response({"detail": "模型 ID / 显示名过长"}, status=status.HTTP_400_BAD_REQUEST)
        if ModelCatalogItem.objects.filter(kind=kind, model_id=model_id).exists():
            return Response({"detail": "该模型已存在，请直接编辑"}, status=status.HTTP_400_BAD_REQUEST)
        # 若与内置同名：视为覆盖/重新启用
        from Intelligent_agent.model_catalog import _BUILTIN_BY_KIND

        builtin_ids = {m["id"] for m in _BUILTIN_BY_KIND.get(kind) or []}
        if model_id in builtin_ids:
            cfg = ModelSystemConfig.get_solo()
            disabled = dict(cfg.disabled_builtins or {})
            ids = [x for x in (disabled.get(kind) or []) if str(x) != model_id]
            disabled[kind] = ids
            cfg.disabled_builtins = disabled
            cfg.save(update_fields=["disabled_builtins", "updated_at"])
        item = ModelCatalogItem.objects.create(
            kind=kind,
            model_id=model_id,
            label=label,
            group=group if kind == ModelCatalogItem.Kind.IMAGE else "",
            enabled=True,
            sort_order=int(data.get("sort_order") or 0),
        )
        return Response(admin_model_config_payload(), status=status.HTTP_201_CREATED)

    def patch(self, request):
        data = request.data or {}
        kind = (data.get("kind") or "").strip()
        model_id = _normalize_model_id(data.get("model_id"))
        if kind not in (ModelCatalogItem.Kind.CHAT, ModelCatalogItem.Kind.VISION, ModelCatalogItem.Kind.IMAGE):
            return Response({"detail": "kind 须为 chat / vision / image"}, status=status.HTTP_400_BAD_REQUEST)
        if not model_id:
            return Response({"detail": "缺少 model_id"}, status=status.HTTP_400_BAD_REQUEST)

        from Intelligent_agent.model_catalog import _BUILTIN_BY_KIND

        builtin_ids = {m["id"] for m in _BUILTIN_BY_KIND.get(kind) or []}
        enabled = data.get("enabled")
        label = data.get("label")
        group = data.get("group")

        if model_id in builtin_ids and "enabled" in data and not any(
            k in data for k in ("label", "group", "sort_order")
        ):
            # 仅切换内置启用状态
            cfg = ModelSystemConfig.get_solo()
            disabled = dict(cfg.disabled_builtins or {})
            ids = [str(x) for x in (disabled.get(kind) or []) if str(x).strip()]
            if enabled is False or str(enabled).lower() in ("0", "false", "no"):
                if model_id not in ids:
                    ids.append(model_id)
                # 若停用的是当前默认，清掉默认让其回落
                if kind == "chat" and cfg.default_chat_model == model_id:
                    cfg.default_chat_model = ""
                if kind == "vision" and cfg.default_vision_model == model_id:
                    cfg.default_vision_model = ""
                if kind == "image" and cfg.default_image_model == model_id:
                    cfg.default_image_model = ""
            else:
                ids = [x for x in ids if x != model_id]
            disabled[kind] = ids
            cfg.disabled_builtins = disabled
            cfg.save()
            return Response(admin_model_config_payload())

        item = ModelCatalogItem.objects.filter(kind=kind, model_id=model_id).first()
        if not item and model_id in builtin_ids:
            # 为内置创建覆盖记录（改显示名/分组）
            base = next((m for m in _BUILTIN_BY_KIND[kind] if m["id"] == model_id), {})
            item = ModelCatalogItem.objects.create(
                kind=kind,
                model_id=model_id,
                label=(label or base.get("label") or model_id),
                group=(group if group is not None else base.get("group") or ""),
                enabled=True,
            )
        if not item:
            return Response({"detail": "模型不存在"}, status=status.HTTP_404_NOT_FOUND)

        fields = []
        if label is not None:
            item.label = (str(label).strip() or item.model_id)[:128]
            fields.append("label")
        if group is not None and item.kind == ModelCatalogItem.Kind.IMAGE:
            item.group = str(group).strip()[:64]
            fields.append("group")
        if "enabled" in data:
            item.enabled = not (
                enabled is False or str(enabled).lower() in ("0", "false", "no")
            )
            fields.append("enabled")
            if not item.enabled:
                cfg = ModelSystemConfig.get_solo()
                if kind == "chat" and cfg.default_chat_model == model_id:
                    cfg.default_chat_model = ""
                    cfg.save(update_fields=["default_chat_model", "updated_at"])
                if kind == "vision" and cfg.default_vision_model == model_id:
                    cfg.default_vision_model = ""
                    cfg.save(update_fields=["default_vision_model", "updated_at"])
                if kind == "image" and cfg.default_image_model == model_id:
                    cfg.default_image_model = ""
                    cfg.save(update_fields=["default_image_model", "updated_at"])
        if "sort_order" in data:
            try:
                item.sort_order = int(data.get("sort_order") or 0)
                fields.append("sort_order")
            except (TypeError, ValueError):
                pass
        if fields:
            item.save(update_fields=fields + ["updated_at"])
        return Response(admin_model_config_payload())

    def delete(self, request):
        kind = (request.data.get("kind") or request.GET.get("kind") or "").strip()
        model_id = _normalize_model_id(request.data.get("model_id") or request.GET.get("model_id"))
        if kind not in (ModelCatalogItem.Kind.CHAT, ModelCatalogItem.Kind.VISION, ModelCatalogItem.Kind.IMAGE):
            return Response({"detail": "kind 须为 chat / vision / image"}, status=status.HTTP_400_BAD_REQUEST)
        if not model_id:
            return Response({"detail": "缺少 model_id"}, status=status.HTTP_400_BAD_REQUEST)

        from Intelligent_agent.model_catalog import _BUILTIN_BY_KIND

        builtin_ids = {m["id"] for m in _BUILTIN_BY_KIND.get(kind) or []}
        if model_id in builtin_ids:
            return Response(
                {"detail": "内置模型不能删除，可停用；仅手动新增的模型可删除"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        item = ModelCatalogItem.objects.filter(kind=kind, model_id=model_id).first()
        if not item:
            return Response({"detail": "模型不存在"}, status=status.HTTP_404_NOT_FOUND)
        cfg = ModelSystemConfig.get_solo()
        if kind == "chat" and cfg.default_chat_model == model_id:
            cfg.default_chat_model = ""
            cfg.save(update_fields=["default_chat_model", "updated_at"])
        if kind == "vision" and cfg.default_vision_model == model_id:
            cfg.default_vision_model = ""
            cfg.save(update_fields=["default_vision_model", "updated_at"])
        if kind == "image" and cfg.default_image_model == model_id:
            cfg.default_image_model = ""
            cfg.save(update_fields=["default_image_model", "updated_at"])
        item.delete()
        return Response(admin_model_config_payload())
