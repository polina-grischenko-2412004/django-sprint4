"""Forms for publishing posts, leaving comments and editing accounts."""

from django import forms
from django.contrib.auth import get_user_model

from .models import Comment, Post


class PostForm(forms.ModelForm):
    """Let authors edit post content without changing ownership."""

    class Meta:
        """Specify editable fields of the Post model."""

        model = Post
        fields = ('title', 'text', 'pub_date', 'location', 'category', 'image')


class CommentForm(forms.ModelForm):
    """Accept only the text of a comment from a visitor."""

    class Meta:
        """Keep the author and parent post out of the public form."""

        model = Comment
        fields = ('text',)


class UserEditForm(forms.ModelForm):
    """Allow an authenticated user to edit their own profile fields."""

    class Meta:
        """Use Django's existing user model without substituting it."""

        model = get_user_model()
        fields = ('first_name', 'last_name', 'username', 'email')
