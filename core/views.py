from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from .models import Follow, Prompt


def index(request):
    if request.user.is_authenticated:
        return redirect('home')

    return render(request, 'index.html')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '').strip()

        user = authenticate(request, username=email, password=password)

        if user is not None:
            login(request, user)
            return redirect('home')

        messages.error(request, 'Invalid email or password.')

    return render(request, 'login.html')


def register(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        fullname = request.POST.get('fullname', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '').strip()

        if not fullname or not email or not password:
            messages.error(request, 'Please fill all required details.')
        elif User.objects.filter(username__iexact=email).exists():
            messages.error(request, 'An account with this email already exists.')
        else:
            name_parts = fullname.split(' ', 1)
            first_name = name_parts[0]
            last_name = name_parts[1] if len(name_parts) > 1 else ''

            User.objects.create_user(
                username=email,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
            )
            messages.success(request, 'Registration successful. Please login.')
            return redirect('login')

    return render(request, 'register.html')


def logout_view(request):
    logout(request)
    return redirect('index')


@login_required(login_url='login')
def home(request):
    return render(request, 'home.html')


@login_required(login_url='login')
def dashboard(request):
    query = request.GET.get('q', '').strip()
    prompts = Prompt.objects.select_related('user').order_by('-created_at')
    users = User.objects.none()

    if query:
        user_filter = (
            Q(username__icontains=query)
            | Q(email__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
        )

        if query.isdigit():
            user_filter |= Q(id=int(query))

        users = User.objects.filter(user_filter).exclude(id=request.user.id).order_by('username')

    following_ids = set(
        Follow.objects.filter(follower=request.user).values_list('following_id', flat=True)
    )

    return render(request, 'dashboard.html', {
        'prompts': prompts,
        'users': users,
        'query': query,
        'following_ids': following_ids,
    })


@login_required(login_url='login')
def add_prompt(request):
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        category = request.POST.get('category', '').strip()
        content = request.POST.get('content', '').strip()

        if not title or not category or not content:
            messages.error(request, 'Please fill all prompt details.')
        else:
            Prompt.objects.create(
                user=request.user,
                title=title,
                category=category,
                content=content,
            )
            messages.success(request, 'Prompt is added')
            return redirect('add_prompt')

    return render(request, 'add_prompt.html')


@login_required(login_url='login')
def edit_prompt(request, prompt_id):
    prompt = get_object_or_404(Prompt, id=prompt_id, user=request.user)

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        category = request.POST.get('category', '').strip()
        content = request.POST.get('content', '').strip()

        if not title or not category or not content:
            messages.error(request, 'Please fill all prompt details.')
        else:
            prompt.title = title
            prompt.category = category
            prompt.content = content
            prompt.save()
            messages.success(request, 'Prompt is updated')
            return redirect('dashboard')

    return render(request, 'edit_prompt.html', {'prompt': prompt})


@login_required(login_url='login')
def choose_edit_prompt(request):
    prompts = Prompt.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'manage_prompts.html', {
        'prompts': prompts,
        'mode': 'edit',
        'title': 'Edit Prompt',
        'description': 'Choose one of your prompts to update.',
    })


@login_required(login_url='login')
def delete_prompt(request, prompt_id):
    prompt = get_object_or_404(Prompt, id=prompt_id, user=request.user)

    if request.method == 'POST':
        prompt.delete()
        messages.success(request, 'Prompt is deleted')
        return redirect('dashboard')

    return render(request, 'delete_prompt.html', {'prompt': prompt})


@login_required(login_url='login')
def choose_delete_prompt(request):
    prompts = Prompt.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'manage_prompts.html', {
        'prompts': prompts,
        'mode': 'delete',
        'title': 'Delete Prompt',
        'description': 'Choose one of your prompts to delete.',
    })


@login_required(login_url='login')
def follow_user(request, user_id):
    if request.method != 'POST':
        return HttpResponseForbidden('Follow requests must use POST.')

    user_to_follow = get_object_or_404(User, id=user_id)

    if user_to_follow == request.user:
        messages.error(request, 'You cannot follow yourself.')
    else:
        Follow.objects.get_or_create(follower=request.user, following=user_to_follow)
        messages.success(request, f'You are now following {user_to_follow.email or user_to_follow.username}.')

    return redirect(f"{request.POST.get('next', 'dashboard')}")


@login_required(login_url='login')
def unfollow_user(request, user_id):
    if request.method != 'POST':
        return HttpResponseForbidden('Unfollow requests must use POST.')

    user_to_unfollow = get_object_or_404(User, id=user_id)
    Follow.objects.filter(follower=request.user, following=user_to_unfollow).delete()
    messages.success(request, f'You unfollowed {user_to_unfollow.email or user_to_unfollow.username}.')

    return redirect(f"{request.POST.get('next', 'dashboard')}")
