from django.contrib import admin
from .models import (
    Devis, CentreAnalyse, Compte, ChargeIndirecte,
    MatierePremiere, MainOeuvre, Produit, FicheTechniqueLigne,
    CommandeClient, CommandeLigne,
)


@admin.register(Devis)
class DevisAdmin(admin.ModelAdmin):
    list_display  = ['numero', 'client', 'produit', 'quantite', 'prix_unitaire', 'statut', 'date_creation']
    list_filter   = ['statut', 'date_creation']
    search_fields = ['client', 'produit', 'numero']
    readonly_fields = ['numero', 'date_creation']


@admin.register(CentreAnalyse)
class CentreAnalyseAdmin(admin.ModelAdmin):
    list_display = ['nom', 'description']


@admin.register(Compte)
class CompteAdmin(admin.ModelAdmin):
    list_display = ['code', 'libelle', 'classe', 'type_charge', 'centre_analyse']
    list_filter = ['classe', 'type_charge', 'centre_analyse']


@admin.register(ChargeIndirecte)
class ChargeIndirecteAdmin(admin.ModelAdmin):
    list_display = ['libelle', 'nature', 'montant', 'centre_analyse']
    list_filter = ['nature', 'centre_analyse']


@admin.register(MatierePremiere)
class MatierePremiereAdmin(admin.ModelAdmin):
    list_display = ['reference', 'nom', 'cout_unitaire', 'unite']


@admin.register(MainOeuvre)
class MainOeuvreAdmin(admin.ModelAdmin):
    list_display = ['description', 'taux_horaire', 'centre_analyse']


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = ['reference', 'nom', 'prix_vente_propose', 'temps_mod_heures']


@admin.register(FicheTechniqueLigne)
class FicheTechniqueLigneAdmin(admin.ModelAdmin):
    list_display = ['produit', 'matiere', 'quantite']


class CommandeLigneInline(admin.TabularInline):
    model = CommandeLigne
    extra = 1


@admin.register(CommandeClient)
class CommandeClientAdmin(admin.ModelAdmin):
    list_display = ['numero', 'client', 'date_commande', 'statut', 'ca', 'mscv', 'resultat_net']
    inlines = [CommandeLigneInline]

 