from django.urls import path

from . import views

urlpatterns = [
    path('', views.ReportCreateView.as_view(), name='report-create'),
    path('my/', views.MyReportsView.as_view(), name='report-my'),
    path('<uuid:pk>/', views.ReportDetailView.as_view(), name='report-detail'),
]
