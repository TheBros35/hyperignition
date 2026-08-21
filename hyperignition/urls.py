from django.urls import include, path

urlpatterns = [
    path("api/vms/", include("vmcontrol.urls")),
    path("", include("vmcontrol.web_urls")),
]
