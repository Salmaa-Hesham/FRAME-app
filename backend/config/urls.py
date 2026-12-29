from django.contrib import admin
from django.urls import include, path
from stream.health import live, ready

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("stream.urls")),
    path("healthz/", live),
    path("readyz/", ready),
]
admin.site.site_header = "FRAME · Content studio"
admin.site.site_title = "FRAME"
admin.site.index_title = "Your streaming catalog"
