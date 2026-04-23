from rest_framework import serializers
from .models import Room, Message, Media
from django.contrib.auth import get_user_model

User = get_user_model()


class MediaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Media
        fields = "__all__"
        read_only_fields = ["id", "uploaded_by", "uploaded_at"]


class MessageSerializer(serializers.ModelSerializer):
    sender_email = serializers.CharField(source="sender.email", read_only=True)
    media = MediaSerializer(read_only=True)

    class Meta:
        model = Message
        fields = [
            "id",
            "room",
            "sender",
            "sender_email",
            "content",
            "timestamp",
            "media",
        ]
        read_only_fields = ["id", "sender", "timestamp", "media"]


class RoomSerializer(serializers.ModelSerializer):
    members_emails = serializers.SerializerMethodField()
    messages = serializers.SerializerMethodField()

    class Meta:
        model = Room
        fields = [
            "id",
            "name",
            "description",
            "members",
            "members_emails",
            "messages",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def get_members_emails(self, obj):
        return [member.email for member in obj.members.all()]

    def get_messages(self, obj):
        # last 50 messages (important for performance)
        msgs = obj.messages.all().order_by("-timestamp")[:50]
        return MessageSerializer(msgs, many=True).data


class PrivateRoomCreateSerializer(serializers.Serializer):
    user_id = serializers.IntegerField()


class GroupRoomCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)

    members = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), many=True)
