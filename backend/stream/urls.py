from django.urls import path
from . import views

urlpatterns = [
    path("auth/session/", views.SessionView.as_view()),
    path("auth/register/", views.RegisterView.as_view()),
    path("auth/login/", views.LoginView.as_view()),
    path("auth/logout/", views.LogoutView.as_view()),
    path("profiles/", views.ProfileListView.as_view()),
    path("profiles/<int:pk>/", views.ProfileDetailView.as_view()),
    path("genres/", views.GenreListView.as_view()),
    path("catalog/", views.CatalogListView.as_view()),
    path("catalog/<slug:slug>/", views.TitleDetailView.as_view()),
    path("home/", views.HomeView.as_view()),
    path("watchlist/", views.WatchlistView.as_view()),
    path("watchlist/<slug:slug>/", views.WatchlistDetailView.as_view()),
    path("progress/", views.ProgressView.as_view()),
    path("videos/<int:pk>/play/", views.PlaybackView.as_view()),
    path("events/", views.EventView.as_view()),
]
