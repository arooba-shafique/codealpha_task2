from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from .models import *
from .forms import *
@login_required
def home(request):
    following_users = request.user.following.values_list('following', flat=True)

    posts = Post.objects.filter(
        Q(user__in=following_users) | Q(user=request.user)
    ).order_by('-timestamp')

    unread_count = request.user.notifications.filter(is_read=False).count()

    return render(request, 'core/home.html', {
        'posts': posts,
        'unread_count': unread_count,
    })

@login_required
def create_post(request):
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.user = request.user
            post.save()
            return redirect('home')
    else:
        form = PostForm()
    return render(request, 'core/create_post.html', {'form': form})

@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if request.method == "POST":
        content = request.POST.get("content")
        if content:
            comment = Comment.objects.create(post=post, user=request.user, content=content)
            if post.user != request.user:
                Notification.objects.create(
                    to_user=post.user,
                    from_user=request.user,
                    notification_type='comment',
                    post=post
                )
        return redirect('home')

@login_required
def toggle_like(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    like, created = Like.objects.get_or_create(post=post, user=request.user)

    if created:
        if post.user != request.user:
            Notification.objects.create(
                to_user=post.user,
                from_user=request.user,
                notification_type='like',
                post=post
            )
    else:
        like.delete()  

    return redirect('home')


from .models import Follow, Notification

@login_required
def toggle_follow(request, user_id):
    target_user = get_object_or_404(User, id=user_id)
    follow, created = Follow.objects.get_or_create(follower=request.user, following=target_user)

    if created:
        Notification.objects.create(
            to_user=target_user,
            from_user=request.user,
            notification_type='follow'
        )
    else:
        follow.delete() 

    return redirect('profile', username=target_user.username)



from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login

def signup(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  
            return redirect('home')
    else:
        form = UserCreationForm()
    return render(request, 'core/signup.html', {'form': form})


@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, id=post_id, user=request.user)  
    if request.method == "POST":
        content = request.POST.get("content")
        if content:
            post.content = content
            post.save()
            return redirect('home')
    return render(request, 'core/edit_post.html', {'post': post})

@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, id=post_id, user=request.user)  
    post.delete()
    return redirect('home')

@login_required
def delete_comment(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id, user=request.user)  
    comment.delete()
    return redirect('home')

from .models import Profile
from django.contrib.auth.forms import UserChangeForm
from django import forms

class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['bio', 'profile_picture']

@login_required
def profile(request, username):
    user = get_object_or_404(User, username=username)
 
    profile, _ = Profile.objects.get_or_create(user=user)
    
    posts = user.posts.all().order_by('-timestamp')
    followers_count = user.followers.count()
    following_count = user.following.count()

    is_following = False
    if request.user.is_authenticated and request.user != user:
        is_following = Follow.objects.filter(follower=request.user, following=user).exists()

    return render(request, 'core/profile.html', {
        'profile_user': user,
        'profile': profile, 
        'posts': posts,
        'followers_count': followers_count,
        'following_count': following_count,
        'is_following': is_following,
    })
@login_required
def edit_profile(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            return redirect('profile', username=request.user.username)
    else:
        form = ProfileForm(instance=profile)
    return render(request, 'core/edit_profile.html', {'form': form})

@login_required
def followers_list(request, username):
    user = get_object_or_404(User, username=username)
    followers = user.followers.all()  
    return render(request, 'core/followers_list.html', {'profile_user': user, 'followers': followers})

@login_required
def following_list(request, username):
    user = get_object_or_404(User, username=username)
    following = user.following.all()  
    return render(request, 'core/following_list.html', {'profile_user': user, 'following': following})

from django.db.models import Q

@login_required
def search(request):
    query = request.GET.get('q', '')
    users = []
    posts = []
    if query:
        users = User.objects.filter(username__icontains=query)
        posts = Post.objects.filter(content__icontains=query)
    return render(request, 'core/search.html', {
        'query': query,
        'users': users,
        'posts': posts,
    })

@login_required
def explore(request):
    posts = Post.objects.all().order_by('-timestamp')
    return render(request, 'core/explore.html', {'posts': posts})

@login_required
def notifications(request):
    notifications = request.user.notifications.all().order_by('-created_at')
    return render(request, 'core/notifications.html', {'notifications': notifications})
@login_required
def mark_notification_read(request, notification_id):
    notification = get_object_or_404(Notification, id=notification_id, to_user=request.user)
    notification.is_read = True
    notification.save()
    return redirect('notifications')

@login_required
def inbox(request):
    
    users = set()
    for msg in request.user.sent_messages.all():
        users.add(msg.receiver)
    for msg in request.user.received_messages.all():
        users.add(msg.sender)
    return render(request, 'core/inbox.html', {'users': users})


@login_required
def chat(request, username):
    user = get_object_or_404(User, username=username)
    messages = Message.objects.filter(
        (Q(sender=request.user, receiver=user) | Q(sender=user, receiver=request.user))
    ).order_by('timestamp')

    Message.objects.filter(receiver=request.user, sender=user, is_read=False).update(is_read=True)

    if request.method == "POST":
        content = request.POST.get("content")
        if content:
            Message.objects.create(sender=request.user, receiver=user, content=content)
            return redirect('chat', username=user.username)

    return render(request, 'core/chat.html', {'chat_user': user, 'messages': messages})

from django.http import JsonResponse

@login_required
def chat_messages(request, username):
    user = get_object_or_404(User, username=username)
    messages = Message.objects.filter(
        (Q(sender=request.user, receiver=user) | Q(sender=user, receiver=request.user))
    ).order_by('timestamp')

    data = [
        {
            "id": msg.id,
            "sender": msg.sender.username,
            "content": msg.content,
            "timestamp": msg.timestamp.strftime("%H:%M"),
            "is_self": msg.sender == request.user,
        }
        for msg in messages
    ]
    return JsonResponse({"messages": data})


def post_detail(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    comments = post.comments.all()
    return render(request, 'core/post_detail.html', {
        'post': post,
        'comments': comments
    })
