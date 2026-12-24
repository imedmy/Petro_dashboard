# apps/parametrage/urls.py
from django.urls import path
from . import views

app_name = 'parametrage'

urlpatterns = [
    path('', views.index, name='index'),
    path('api/<slug:ref>/', views.api_liste, name='api_liste'),
    path('api/<slug:ref>/<str:code>/', views.api_detail, name='api_detail'),
    path('<slug:ref>/export/', views.export_excel, name='export'),
    path('<slug:ref>/', views.liste, name='liste'),
]
