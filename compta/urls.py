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
    path('commande/',                    views.commande_list,   name='commande_list'),
    path('commande/nouveau/',           views.commande_create, name='commande_create'),
    path('commande/<int:pk>/',          views.commande_detail, name='commande_detail'),
    path('commande/<int:pk>/modifier/', views.commande_update, name='commande_update'),
    path('commande/<int:pk>/supprimer/',views.commande_delete, name='commande_delete'),
    path('commande/<int:pk>/simuler/',  views.simulateur_commande, name='simulateur_commande'),
    path('comptes/',                     views.comptes_list,    name='comptes_list'),
    path('comptes/nouveau/',            views.comptes_create,  name='comptes_create'),
    path('comptes/<int:pk>/modifier/',  views.comptes_update,  name='comptes_update'),
    path('comptes/<int:pk>/supprimer/', views.comptes_delete,  name='comptes_delete'),
    path('produits/',                   views.produits_list,   name='produits_list'),
    path('produits/nouveau/',          views.produits_create, name='produits_create'),
    path('produits/<int:pk>/',         views.produits_detail, name='produits_detail'),
    path('produits/<int:pk>/modifier/',views.produits_update, name='produits_update'),
    path('produits/<int:pk>/supprimer/',views.produits_delete, name='produits_delete'),
    path('analyse/',                    views.analyse,         name='analyse'),
]