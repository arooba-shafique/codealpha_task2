import json
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth import get_user_model
from channels.db import database_sync_to_async
from .models import Message

User = get_user_model()

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.other_username = self.scope['url_route']['kwargs']['username']
        self.user = self.scope["user"]

        # Room name based on usernames (alphabetical)
        self.room_name = f"chat_{min(self.user.username, self.other_username)}_{max(self.user.username, self.other_username)}"
        self.room_group_name = f"chat_{self.room_name}"

        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    # Receive message from WebSocket
    async def receive(self, text_data):
        data = json.loads(text_data)
        content = data.get('content')
        typing = data.get('typing')
        read_receipt = data.get('read')

        # Typing indicator
        if typing is not None:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'typing_indicator',
                    'user': self.user.username,
                    'typing': typing
                }
            )
            return

        # Read receipt
        if read_receipt is not None:
            # Mark messages as read in DB
            await self.mark_messages_read(self.other_username)
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'read_receipt',
                    'user': self.user.username
                }
            )
            return

        # Save message
        msg = await self.save_message(self.user.username, self.other_username, content)

        # Send message to room group
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'message': content,
                'sender': self.user.username,
                'timestamp': msg.timestamp.strftime("%H:%M"),
                'id': msg.id
            }
        )

    # Receive message from room group
    async def chat_message(self, event):
        await self.send(text_data=json.dumps(event))

    async def typing_indicator(self, event):
        await self.send(text_data=json.dumps(event))

    async def read_receipt(self, event):
        await self.send(text_data=json.dumps({
            'read': True,
            'user': event['user']
        }))

    @database_sync_to_async
    def save_message(self, sender_username, receiver_username, content):
        sender = User.objects.get(username=sender_username)
        receiver = User.objects.get(username=receiver_username)
        return Message.objects.create(sender=sender, receiver=receiver, content=content)

    @database_sync_to_async
    def mark_messages_read(self, sender_username):
        sender = User.objects.get(username=sender_username)
        Message.objects.filter(sender=sender, receiver=self.user, is_read=False).update(is_read=True)
