from inbox.models import Message


def campusly(request):
    """Unread badges for the navigation."""
    if not request.user.is_authenticated:
        return {}
    return {
        'unread_notifications': request.user.notifications.filter(read=False).count(),
        'unread_messages': Message.objects.unread_for(request.user).count(),
    }
