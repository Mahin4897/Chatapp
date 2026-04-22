import json
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import AnonymousUser
from asgiref.sync import sync_to_async

from .models import Room, Message


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope["url_route"]["kwargs"]["room_id"]
        self.room_group_name = f"chat_{self.room_id}"
        self.user = self.scope["user"]

        # 1. AUTH CHECK
        if self.user is None or isinstance(self.user, AnonymousUser):
            await self.close(code=4001)  # Custom auth error code
            return

        # 2. ROOM CHECK
        is_member = await self.is_room_member(self.room_id, self.user.id)

        if not is_member:
            await self.close()
            return

        # 3. JOIN ROOM GROUP
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)

        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    # RECEIVE MESSAGE FROM CLIENT
    async def receive(self, text_data):
        data = json.loads(text_data)
        message = data.get("message")

        if not message:
            return

        # save message to DB
        saved_message = await self.save_message(self.room_id, self.user, message)

        # broadcast to group
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_message",
                "message": message,
                "sender": self.user.email,
                "message_id": saved_message.id,
            },
        )

    # SEND MESSAGE TO WEBSOCKET
    async def chat_message(self, event):
        await self.send(text_data=json.dumps(event))

    # -------------------------
    # DB OPERATIONS (SYNC WRAPS)
    # -------------------------

    @sync_to_async
    def is_room_member(self, room_id, user_id):
        return Room.objects.filter(id=room_id, members__id=user_id).exists()

    @sync_to_async
    def save_message(self, room_id, user, message):
        room = Room.objects.get(id=room_id)

        return Message.objects.create(room=room, sender=user, content=message)
