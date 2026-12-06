"""Views for the public blog, user profiles and comments."""

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView

from .forms import CommentForm, PostForm, UserEditForm
from .models import Category, Comment, Post


User = get_user_model()
POSTS_PER_PAGE = 10


class RegisterView(CreateView):
    """Create accounts using Django's built-in user creation form."""

    form_class = UserCreationForm
    template_name = 'registration/registration_form.html'
    success_url = reverse_lazy('login')


def published_posts(queryset=None):
    """Return only visible posts in reverse publication order."""
    if queryset is None:
        queryset = Post.objects.all()
    return (
        queryset.filter(
            is_published=True,
            pub_date__lte=timezone.now(),
            category__is_published=True,
        )
        .select_related('author', 'category', 'location')
        .annotate(comment_count=Count('comments'))
        .order_by('-pub_date')
    )


def posts_with_comment_counts(queryset):
    """Add the fields needed to render post cards efficiently."""
    return (
        queryset.select_related('author', 'category', 'location')
        .annotate(comment_count=Count('comments'))
        .order_by('-pub_date')
    )


def paginate(request, posts):
    """Return a page of at most ten posts."""
    return Paginator(posts, POSTS_PER_PAGE).get_page(request.GET.get('page'))


def index(request):
    """Show the newest publicly available posts on the main page."""
    return render(request, 'blog/index.html', {
        'page_obj': paginate(request, published_posts()),
    })


def category_posts(request, category_slug):
    """Display published posts within an existing visible category."""
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True,
    )
    posts = published_posts(Post.objects.filter(category=category))
    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': paginate(request, posts),
    })


def profile(request, username):
    """Show an author's posts; only the author sees hidden or future posts."""
    profile_user = get_object_or_404(User, username=username)
    if request.user.is_authenticated and request.user == profile_user:
        posts = posts_with_comment_counts(
            Post.objects.filter(author=profile_user),
        )
    else:
        posts = published_posts(Post.objects.filter(author=profile_user))
    return render(request, 'blog/profile.html', {
        'profile': profile_user,
        'page_obj': paginate(request, posts),
    })


@login_required
def edit_profile(request):
    """Allow a user to edit only their own name and contact details."""
    form = UserEditForm(request.POST or None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        return redirect('blog:profile', username=user.username)
    return render(request, 'blog/user.html', {'form': form})


def visible_post_or_404(request, post_id):
    """Permit authors to see their drafts, but hide them from everyone else."""
    post = get_object_or_404(
        Post.objects.select_related('author', 'category', 'location'),
        pk=post_id,
    )
    is_author = request.user.is_authenticated and request.user == post.author
    is_public = (
        post.is_published
        and post.pub_date <= timezone.now()
        and post.category_id is not None
        and post.category.is_published
    )
    if not (is_author or is_public):
        raise Http404('Публикация недоступна')
    return post


def render_post_detail(request, post, form=None):
    """Render a post with its comments and a comment form."""
    comments = (
        Comment.objects.filter(post=post)
        .select_related('author')
        .order_by('created_at', 'pk')
    )
    return render(request, 'blog/detail.html', {
        'post': post,
        'comments': comments,
        'form': form if form is not None else CommentForm(),
    })


def post_detail(request, post_id):
    """Display a post and its comments if the visitor can access it."""
    post = visible_post_or_404(request, post_id)
    return render_post_detail(request, post)


@login_required
def create_post(request):
    """Create a post and return the author to their profile."""
    form = PostForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def edit_post(request, post_id):
    """Only an author may update an existing post."""
    post = get_object_or_404(Post, pk=post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post.pk)
    form = PostForm(
        request.POST or None,
        request.FILES or None,
        instance=post,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post.pk)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def delete_post(request, post_id):
    """Confirm and delete a post owned by the user or a staff member."""
    post = get_object_or_404(Post, pk=post_id)
    if request.user != post.author and not request.user.is_staff:
        return redirect('blog:post_detail', post_id=post.pk)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:index')
    return render(request, 'blog/create.html', {
        'form': PostForm(instance=post),
    })


@login_required
def add_comment(request, post_id):
    """Attach a submitted comment to a post and its authenticated author."""
    post = visible_post_or_404(request, post_id)
    if request.method != 'POST':
        return redirect('blog:post_detail', post_id=post_id)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render_post_detail(request, post, form)


@login_required
def edit_comment(request, post_id, comment_id):
    """Allow the author of a comment to edit its text."""
    comment = get_object_or_404(
        Comment, pk=comment_id, post_id=post_id,
    )
    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)
    form = CommentForm(request.POST or None, instance=comment)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {
        'comment': comment,
        'form': form,
    })


@login_required
def delete_comment(request, post_id, comment_id):
    """Confirm deletion of a comment without exposing other users' data."""
    comment = get_object_or_404(
        Comment, pk=comment_id, post_id=post_id,
    )
    if request.user != comment.author and not request.user.is_staff:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment})
