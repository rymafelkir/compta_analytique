from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column, Submit, HTML, Fieldset
from .models import (
    Devis, CommandeClient, CommandeLigne, Produit, MatierePremiere,
    MainOeuvre, ChargeIndirecte, CentreAnalyse, Compte, FicheTechniqueLigne
)


class DevisForm(forms.ModelForm):
    class Meta:
        model = Devis
        fields = ['client', 'produit', 'description', 'statut',
                  'quantite', 'prix_unitaire', 'cout_variable_unit', 'charges_fixes']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 2}),
        }
        labels = {
            'client':            'Client',
            'produit':           'Produit / Prestation',
            'description':       'Description (optionnel)',
            'statut':            'Statut',
            'quantite':          'Quantité (unités)',
            'prix_unitaire':     'Prix Unitaire (DA)',
            'cout_variable_unit': 'Coût Variable Unitaire (DA)',
            'charges_fixes':     'Charges Fixes Totales (DA)',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Fieldset('📋 Identification',
                Row(Column('client', css_class='col-md-6'),
                    Column('produit', css_class='col-md-6')),
                Row(Column('description', css_class='col-md-8'),
                    Column('statut', css_class='col-md-4')),
            ),
            Fieldset('💰 Paramètres Économiques',
                Row(Column('quantite', css_class='col-md-6'),
                    Column('prix_unitaire', css_class='col-md-6')),
                Row(Column('cout_variable_unit', css_class='col-md-6'),
                    Column('charges_fixes', css_class='col-md-6')),
            ),
            Submit('submit', '💾 Enregistrer le Devis', css_class='btn btn-primary btn-lg w-100 mt-3'),
        )


class ProduitForm(forms.ModelForm):
    class Meta:
        model = Produit
        fields = ['reference', 'nom', 'prix_vente_propose', 'temps_mod_heures']


class FicheTechniqueLigneForm(forms.ModelForm):
    class Meta:
        model = FicheTechniqueLigne
        fields = ['produit', 'matiere', 'quantite']


class CommandeClientForm(forms.ModelForm):
    class Meta:
        model = CommandeClient
        fields = ['client', 'date_commande', 'statut', 'charges_fixes']


class CommandeLigneForm(forms.ModelForm):
    class Meta:
        model = CommandeLigne
        fields = ['commande', 'produit', 'quantite', 'prix_vente_unitaire']


class MatierePremiereForm(forms.ModelForm):
    class Meta:
        model = MatierePremiere
        fields = ['reference', 'nom', 'cout_unitaire', 'unite']


class MainOeuvreForm(forms.ModelForm):
    class Meta:
        model = MainOeuvre
        fields = ['description', 'taux_horaire', 'centre_analyse']


class ChargeIndirecteForm(forms.ModelForm):
    class Meta:
        model = ChargeIndirecte
        fields = ['libelle', 'montant', 'nature', 'centre_analyse']


class CompteForm(forms.ModelForm):
    class Meta:
        model = Compte
        fields = ['code', 'libelle', 'classe', 'type_charge', 'centre_analyse']


class CentreAnalyseForm(forms.ModelForm):
    class Meta:
        model = CentreAnalyse
        fields = ['nom', 'description']
