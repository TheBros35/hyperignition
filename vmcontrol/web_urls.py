from django.urls import path

from . import web_views

# HTML dashboard, mounted at "/" from the project urls.
urlpatterns = [
    path("", web_views.dashboard, name="dashboard"),
    path("<str:vm_name>/start/", web_views.dashboard_start, name="dashboard-start"),
    path("<str:vm_name>/stop/", web_views.dashboard_stop, name="dashboard-stop"),
]
