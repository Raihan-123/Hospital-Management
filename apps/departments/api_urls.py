from rest_framework.routers import DefaultRouter
from .api_views import DepartmentViewSet

router = DefaultRouter()
router.register("departments", DepartmentViewSet, basename="department")

urlpatterns = router.urls
