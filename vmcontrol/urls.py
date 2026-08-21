from django.urls import path

from . import views

# JSON API, mounted under /api/vms/ from the project urls.
urlpatterns = [
    path("", views.vm_list, name="vm-list"),
    path("<str:vm_name>/status/", views.vm_status, name="vm-status"),
    path("<str:vm_name>/start/", views.vm_start, name="vm-start"),
    path("<str:vm_name>/stop/", views.vm_stop, name="vm-stop"),
]
