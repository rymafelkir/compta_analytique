from django.urls import path
from django.urls import path
from . import views

urlpatterns = [
    path('',                            views.dashboard,       name='dashboard'),
    path('devis/',                      views.devis_list,      name='devis_list'),
    path('devis/nouveau/',              views.devis_create,    name='devis_create'),
    path('devis/<int:pk>/',             views.devis_detail,    name='devis_detail'),
    path('devis/<int:pk>/modifier/',    views.devis_update,    name='devis_update'),
    path('devis/<int:pk>/supprimer/',   views.devis_delete,    name='devis_delete'),
    path('devis/<int:pk>/simuler/',     views.simulateur,      name='simulateur'),
    path('devis/<int:pk>/dupliquer/',   views.devis_dupliquer, name='devis_dupliquer'),
    path('export/excel/',               views.export_excel,    name='export_excel'),
    path('analyse/',                    views.analyse,         name='analyse'),
]