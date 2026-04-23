from rest_framework.viewsets import ReadOnlyModelViewSet, ModelViewSet
from .models import Room, Media
from .serializers import (
    RoomSerializer,
    GroupRoomCreateSerializer,
    PrivateRoomCreateSerializer,
    MediaSerializer,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth import get_user_model
from .services import get_or_create_private_room
from django.shortcuts import get_object_or_404

# Create your views here.
User = get_user_model()


class RoomViewSet(ReadOnlyModelViewSet):
    queryset = Room.objects.all()
    serializer_class = RoomSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Room.objects.filter(members=self.request.user)


class CreateGroupRoomAPIView(GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = GroupRoomCreateSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        name = serializer.validated_data["name"]
        member_ids = serializer.validated_data["members"]

        users = User.objects.filter(id__in=member_ids)

        if users.count() != len(set(member_ids)):
            return Response(
                {"error": "Some users not found"}, status=status.HTTP_400_BAD_REQUEST
            )

        room = Room.objects.create(name=name, is_private=False, created_by=request.user)

        room.members.add(request.user)
        room.members.add(*users)

        return Response({"room_id": room.id})


class PrivateRoomAPIView(GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PrivateRoomCreateSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        other_user_id = serializer.validated_data["user_id"]

        if other_user_id == request.user.id:
            return Response(
                {"error": "Cannot chat with yourself"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            other_user = get_object_or_404(User, id=other_user_id)
        except User.DoesNotExist:
            return Response(
                {"error": "User not found"}, status=status.HTTP_404_NOT_FOUND
            )

        room = get_or_create_private_room(request.user, other_user)

        return Response({"room_id": room.id})


class MediaViewset(ModelViewSet):
    queryset = Media.objects.all()
    serializer_class = MediaSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user)
