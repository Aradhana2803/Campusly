from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.ratelimit import too_many
from posts.models import Post

from .forms import MessageForm
from .models import Conversation, Message, Notification, notify


@login_required
def conversation_list(request):
    threads = (
        Conversation.for_user(request.user)
        .select_related('post', 'starter', 'recipient')
        .annotate(unread=Count('messages', filter=Q(messages__read_at__isnull=True) & ~Q(messages__sender=request.user)))
        .order_by('-updated_at')
    )
    page = Paginator(threads, 20).get_page(request.GET.get('page'))
    for thread in page:
        thread.partner = thread.other(request.user)
    return render(request, 'inbox/list.html', {'page_obj': page})


def _send(request, thread, body):
    Message.objects.create(conversation=thread, sender=request.user, body=body)
    Conversation.objects.filter(pk=thread.pk).update(updated_at=timezone.now())
    other = thread.other(request.user)
    url = reverse('inbox:thread', args=[thread.pk])
    # One unread notification per thread is enough.
    if not other.notifications.filter(url=url, read=False).exists():
        name = request.user.first_name or request.user.username
        notify(other, 'MESSAGE', f'New message from {name} about "{thread.post.title}"', url)


@login_required
def start(request, post_pk):
    """Message the owner of a listing."""
    post = get_object_or_404(Post.objects.select_related('user__profile'), pk=post_pk, is_active=True)
    if post.user == request.user:
        messages.info(request, 'This is your own listing.')
        return redirect('posts:post_detail', pk=post.pk)
    existing = Conversation.objects.filter(post=post, starter=request.user, recipient=post.user).first()
    if existing:
        return redirect('inbox:thread', pk=existing.pk)
    if not post.user.profile.allow_messages or not post.is_open:
        messages.info(request, 'This listing is not accepting new messages.')
        return redirect('posts:post_detail', pk=post.pk)

    form = MessageForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        if too_many(request, 'message', 30, 600):
            form.add_error(None, 'You are sending messages too quickly. Try again in a few minutes.')
        else:
            thread, _ = Conversation.objects.get_or_create(post=post, starter=request.user, recipient=post.user)
            _send(request, thread, form.cleaned_data['body'])
            return redirect('inbox:thread', pk=thread.pk)
    return render(request, 'inbox/start.html', {'form': form, 'post': post})


@login_required
def thread(request, pk):
    # Scoped to participants: anyone else gets a 404.
    conversation = get_object_or_404(
        Conversation.for_user(request.user).select_related('post', 'starter', 'recipient'), pk=pk
    )
    form = MessageForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        if too_many(request, 'message', 30, 600):
            form.add_error(None, 'You are sending messages too quickly. Try again in a few minutes.')
        else:
            _send(request, conversation, form.cleaned_data['body'])
            return redirect('inbox:thread', pk=pk)
    conversation.messages.exclude(sender=request.user).filter(read_at__isnull=True).update(read_at=timezone.now())
    request.user.notifications.filter(url=reverse('inbox:thread', args=[pk]), read=False).update(read=True)
    return render(request, 'inbox/thread.html', {
        'thread': conversation,
        'partner': conversation.other(request.user),
        'chat': conversation.messages.select_related('sender'),
        'form': form,
    })


@login_required
def notifications(request):
    page = Paginator(request.user.notifications.all(), 20).get_page(request.GET.get('page'))
    return render(request, 'inbox/notifications.html', {'page_obj': page})


@login_required
@require_POST
def open_notification(request, pk):
    note = get_object_or_404(Notification, pk=pk, user=request.user)
    note.read = True
    note.save(update_fields=['read'])
    return redirect(note.url or 'inbox:notifications')


@login_required
@require_POST
def read_all(request):
    request.user.notifications.filter(read=False).update(read=True)
    return redirect('inbox:notifications')
