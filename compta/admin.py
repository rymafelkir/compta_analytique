from django.contrib import admin
from .models import Devis
 
@admin.register(Devis)
class DevisAdmin(admin.ModelAdmin):
    list_display  = ['numero', 'client', 'produit', 'quantite', 'prix_unitaire', 'statut', 'date_creation']
    list_filter   = ['statut', 'date_creation']
    search_fields = ['client', 'produit', 'numero']
    readonly_fields = ['numero', 'date_creation']
 