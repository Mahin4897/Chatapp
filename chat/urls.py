from django.urls import path
from .views import RoomViewSet, CreateGroupRoomAPIView, PrivateRoomAPIView, MediaViewset
from rest_framework.routers import DefaultRouter

router = DefaultRouter()
router.register(r"rooms", RoomViewSet, basename="room")
router.register(r"media", MediaViewset, basename="media")

urlpatterns = [
    path("rooms/group/", CreateGroupRoomAPIView.as_view(), name="create_group_room"),
    path("rooms/private/", PrivateRoomAPIView.as_view(), name="create_private_room"),
] + router.urls
