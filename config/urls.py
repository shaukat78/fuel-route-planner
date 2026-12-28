from django.urls import path
from planner.views import plan, home
urlpatterns = [path("", home), path("api/plan/", plan)]
