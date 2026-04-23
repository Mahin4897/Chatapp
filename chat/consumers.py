import json
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import AnonymousUser
from asgiref.sync import sync_to_async

from .models import Room, Message, Media


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope["url_route"]["kwargs"]["room_id"]
        self.room_group_name = f"chat_{self.room_id}"
        self.user = self.scope["user"]

        # AUTH
        if self.user is None or isinstance(self.user, AnonymousUser):
            await self.close(code=4001)
            return

        # ROOM PERMISSION
        is_member = await self.is_room_member(self.room_id, self.user.id)
        if not is_member:
            await self.close()
            return

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    # -------------------------
    # RECEIVE FROM FRONTEND
    # -------------------------
    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
        except:
            return  # ignore bad payload

        message = data.get("message")
        media_id = data.get("media_id")

        # nothing sent
        if not message and not media_id:
            return

        # validate media if exists
        media = None
        if media_id:
            media = await self.get_media(media_id)
            if not media:
                return  # invalid media

        # save message
        saved_message = await self.save_message(self.room_id, self.user, message, media)

        # broadcast
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_message",
                "message": saved_message.content,
                "media_url": saved_message.media.file.url
                if saved_message.media
                else None,
                "sender": self.user.email,
                "message_id": saved_message.id,
                "timestamp": str(saved_message.timestamp),
            },
        )

    # -------------------------
    # SEND TO CLIENT
    # -------------------------
    async def chat_message(self, event):
        await self.send(text_data=json.dumps(event))

    # -------------------------
    # DB OPERATIONS
    # -------------------------

    @sync_to_async
    def is_room_member(self, room_id, user_id):
        return Room.objects.filter(id=room_id, members__id=user_id).exists()

    @sync_to_async
    def get_media(self, media_id):
        return Media.objects.filter(id=media_id).first()

    @sync_to_async
    def save_message(self, room_id, user, message, media):
        room = Room.objects.get(id=room_id)

        return Message.objects.create(
            room=room, sender=user, content=message if message else "", media=media
        )
