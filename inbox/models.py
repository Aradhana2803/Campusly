from django.contrib.auth.models import User
from django.db import models


class Conversation(models.Model):
    """A private thread between two students about one listing."""
    post = models.ForeignKey('posts.Post', on_delete=models.CASCADE, related_name='conversations')
    starter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='conversations_started')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='conversations_received')
    updated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-updated_at']
        constraints = [
            models.UniqueConstraint(fields=['post', 'starter', 'recipient'], name='unique_conversation'),
            models.CheckConstraint(condition=~models.Q(starter=models.F('recipient')), name='no_self_chat'),
        ]

    def __str__(self):
        return f'{self.starter} -> {self.recipient}: {self.post}'

    @classmethod
    def for_user(cls, user):
        return cls.objects.filter(models.Q(starter=user) | models.Q(recipient=user))

    def other(self, user):
        return self.recipient if user.pk == self.starter_id else self.starter


class MessageQuerySet(models.QuerySet):
    def unread_for(self, user):
        return self.filter(
            models.Q(conversation__starter=user) | models.Q(conversation__recipient=user),
            read_at__isnull=True,
        ).exclude(sender=user)


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='messages_sent')
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(blank=True, null=True)

    objects = MessageQuerySet.as_manager()

    class Meta:
        ordering = ['created_at', 'id']


class Notification(models.Model):
    class Kind(models.TextChoices):
        MESSAGE = 'MESSAGE', 'Message'
        LISTING = 'LISTING', 'Listing'
        ACCOUNT = 'ACCOUNT', 'Account'
        MODERATION = 'MODERATION', 'Moderation'

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    kind = models.CharField(max_length=12, choices=Kind.choices)
    text = models.CharField(max_length=255)
    url = models.CharField(max_length=200, blank=True)
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        indexes = [models.Index(fields=['user', 'read'], name='notif_unread_idx')]


def notify(user, kind, text, url=''):
    return Notification.objects.create(user=user, kind=kind, text=text[:255], url=url)
