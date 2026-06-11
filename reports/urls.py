from django.urls import path

from . import views

urlpatterns = [
    path("", views.reports_home, name="reports_home"),
    path("me/", views.lawyer_dashboard, name="reports_lawyer"),
    path("team/", views.manager_dashboard, name="reports_manager"),
    path("exec/", views.executive_dashboard, name="reports_executive"),

    path("api/me/", views.lawyer_json, name="reports_api_lawyer"),
    path("api/team/", views.manager_json, name="reports_api_manager"),
    path("api/exec/", views.executive_json, name="reports_api_executive"),
]
