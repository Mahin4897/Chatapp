from django.db import models


# Create your models here.
class Room(models.Model):
    name = models.CharField(max_length=255, blank=True, null=True)
    members = models.ManyToManyField("users.CustomUser", related_name="chat_rooms")
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    pair_key = models.CharField(max_length=255, unique=True, null=True, blank=True)
    is_private = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class Media(models.Model):
    file = models.FileField(upload_to="chat_media/")
    uploaded_by = models.ForeignKey("users.CustomUser", on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)


class Message(models.Model):
    room = models.ForeignKey(Room, related_name="messages", on_delete=models.CASCADE)
    sender = models.ForeignKey(
        "users.CustomUser", related_name="sent_messages", on_delete=models.CASCADE
    )
    content = models.TextField()
    media = models.ForeignKey(Media, on_delete=models.SET_NULL, null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender.username}: {self.content[:20]}..."

    class Meta:
        ordering = ["timestamp"]
