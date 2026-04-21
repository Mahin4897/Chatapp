from .models import Room
from django.db import IntegrityError


def generate_pair_key(user1, user2):
    ids = sorted([user1.id, user2.id])
    return f"{ids[0]}_{ids[1]}"


def get_or_create_private_room(user1, user2):
    pair_key = generate_pair_key(user1, user2)

    try:
        room, created = Room.objects.get_or_create(
            pair_key=pair_key, defaults={"is_private": True}
        )
    except IntegrityError:
        # Another request created it at the same time
        room = Room.objects.get(pair_key=pair_key)

    if created:
        room.members.add(user1, user2)

    return room
