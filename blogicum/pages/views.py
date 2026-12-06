"""Static pages and custom HTTP error handlers."""

from django.shortcuts import render
from django.views.generic import TemplateView


class AboutPage(TemplateView):
    """Show the information about the project."""

    template_name = 'pages/about.html'


class RulesPage(TemplateView):
    """Show the rules of the blog."""

    template_name = 'pages/rules.html'


def page_not_found(request, exception):
    """Render the custom error page for an unknown URL."""
    return render(request, 'pages/404.html', status=404)


def server_error(request):
    """Render the custom page for an unexpected server error."""
    return render(request, 'pages/500.html', status=500)


def csrf_failure(request, reason='', exception=None):
    """Show a custom error page for failed CSRF validation."""
    return render(request, 'pages/403csrf.html', status=403)
